import os
import time
from datetime import UTC, datetime
from statistics import median
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from taskiq import InMemoryBroker

from src.bootstrap import create_app
from src.config import Settings
from src.infrastructure.deadline_tasks import register_deadlines
from src.infrastructure.memory import MemoryDatabase
from tests.test_workflow import SECRET, event, request, setup_course, submit


async def test_taskiq_redelivery_without_external_services():
    db = MemoryDatabase()
    async with db.transaction() as repo:
        await repo.save("assignments", {"id": "a", "course_id": "c", "date_end": "2020-01-01"})
        await repo.save("enrollments", {"id": "e", "course_id": "c", "student_id": "s"})
    broker = InMemoryBroker()
    task = register_deadlines(broker, db, Settings())
    await broker.startup()
    try:
        for expected in [1, 0]:
            result = await (await task.kiq()).wait_result(timeout=5)
            assert result.return_value == expected
    finally:
        await broker.shutdown()


@pytest.fixture
def redis_settings():
    url = os.getenv("COURSE_TEST_REDIS_URL")
    if not url:
        pytest.skip("Set COURSE_TEST_REDIS_URL to run Redis integration tests")
    return Settings(
        database_url="memory",
        redis_url=url,
        redis_prefix=f"lab07:{uuid4()}",
        jwt_algorithm="HS256",
        jwt_key=SECRET,
        webhook_key=SECRET,
    )


def client_for(config):
    return TestClient(create_app(config, clock=lambda: datetime(2026, 10, 11, 12, tzinfo=UTC)))


def test_webhook_invalidates_only_after_success_and_owner_check(redis_settings):
    with client_for(redis_settings) as client:
        _, aid = setup_course(client)
        attempt = submit(client, aid).json()
        path = f"submissions/{attempt['id']}/artifacts"
        reader = AsyncMock()
        client.app.state.artifacts = reader
        reader.links.side_effect = [["https://example.org/first"], ["https://example.org/final"]]
        assert request(client, "student", "GET", path).json() == ["https://example.org/first"]
        assert request(client, "other", "GET", path).status_code == 403
        body = {
            "event_id": str(uuid4()),
            "submission_id": attempt["id"],
            "run_id": attempt["run_id"],
            "status": "COMPLETED",
        }
        assert event(client, body).status_code == 422
        assert request(client, "student", "GET", path).json() == ["https://example.org/first"]
        assert event(client, {**body, "mark": 85, "verdict": "PASSED"}).status_code == 204
        assert request(client, "student", "GET", path).json() == ["https://example.org/final"]
        assert reader.links.await_count == 2


def test_limiter_returns_retry_after_and_recovers(redis_settings):
    config = redis_settings.model_copy(update={"artifact_limit": 30, "artifact_window": 2})
    with client_for(config) as client:
        _, aid = setup_course(client)
        attempt = submit(client, aid).json()
        path = f"submissions/{attempt['id']}/artifacts"
        client.app.state.artifacts = AsyncMock()
        client.app.state.artifacts.links.return_value = []
        for _ in range(30):
            assert request(client, "student", "GET", path).status_code == 200
        blocked = request(client, "student", "GET", path)
        assert blocked.status_code == 429
        assert blocked.json()["message"] == "Rate limit exceeded"
        assert 1 <= int(blocked.headers["Retry-After"]) <= 2
        assert request(client, "professor", "GET", path).status_code == 200
        time.sleep(2.05)
        assert request(client, "student", "GET", path).status_code == 200


@pytest.mark.parametrize("enabled", [False, True])
def test_compare_cache_modes(redis_settings, enabled):
    import asyncio

    async def remote(_id):
        await asyncio.sleep(0.01)
        return ["https://example.org/report"]

    with client_for(
        redis_settings.model_copy(update={"artifact_cache_enabled": enabled})
    ) as client:
        _, aid = setup_course(client)
        attempt = submit(client, aid).json()
        reader = AsyncMock()
        reader.links.side_effect = remote
        client.app.state.artifacts = reader
        elapsed = []
        for _ in range(10):
            start = time.perf_counter()
            response = request(client, "student", "GET", f"submissions/{attempt['id']}/artifacts")
            elapsed.append((time.perf_counter() - start) * 1000)
            assert response.json() == ["https://example.org/report"]
        assert reader.links.await_count == (1 if enabled else 10)
        print(
            f"Cache enabled={enabled} calls={reader.links.await_count} first_ms={elapsed[0]:.1f} median_next_ms={median(elapsed[1:]):.1f}"
        )


def test_duplicate_completion_preserves_cached_final_result(redis_settings):
    with client_for(redis_settings) as client:
        _, aid = setup_course(client)
        attempt = submit(client, aid).json()
        body = {
            "event_id": str(uuid4()),
            "submission_id": attempt["id"],
            "run_id": attempt["run_id"],
            "status": "COMPLETED",
            "mark": 70,
            "verdict": "PASSED",
        }
        assert event(client, body).status_code == 204
        path = f"submissions/{attempt['id']}/artifacts"
        reader = AsyncMock()
        client.app.state.artifacts = reader
        reader.links.return_value = ["https://example.org/final"]
        assert request(client, "student", "GET", path).json() == ["https://example.org/final"]
        assert event(client, body).status_code == 204
        assert request(client, "student", "GET", path).json() == ["https://example.org/final"]
        assert reader.links.await_count == 1


async def test_cache_ttl_and_temporary_links(redis_settings):
    import asyncio

    from redis.asyncio import Redis

    from src.infrastructure.redis_artifacts import RedisArtifactCache

    config = redis_settings.model_copy(update={"artifact_cache_ttl": 1})
    async with Redis.from_url(config.redis_url) as redis:
        cache = RedisArtifactCache(redis, config)
        key = ("submission", "run", "COMPLETED")
        await cache.put(*key, ["https://example.org/report?expires=5"])
        assert await cache.get(*key) is None
        await cache.put(*key, ["https://example.org/report"])
        assert await cache.get(*key) == ["https://example.org/report"]
        await asyncio.sleep(1.05)
        assert await cache.get(*key) is None
