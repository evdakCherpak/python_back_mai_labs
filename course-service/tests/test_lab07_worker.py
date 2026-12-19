import asyncio
import json
import os
import signal
import subprocess
import sys
from contextlib import ExitStack, contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from redis.asyncio import Redis
from sqlalchemy.engine import make_url

from src.application.catalog import Catalog
from src.domain.policies import Actor
from src.infrastructure.postgres.database import PostgresDatabase


@contextmanager
def process(args, env, log):
    command = [str(Path(sys.executable).with_name("taskiq")), *args]
    with log.open("w") as stream:
        child = subprocess.Popen(
            command, env=env, stdout=stream, stderr=stream, start_new_session=True
        )
        try:
            yield child
        finally:
            if child.poll() is None:
                os.killpg(child.pid, signal.SIGTERM)
                try:
                    child.wait(10)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                    child.wait()


@pytest.mark.parametrize("unavailable", [False, True])
async def test_scheduler_and_worker(unavailable, tmp_path):
    redis_url = os.getenv("COURSE_TEST_REDIS_URL")
    url = os.getenv("COURSE_TEST_DATABASE_URL")
    if not redis_url or not url:
        pytest.skip("Set both test database and Redis URLs for the Taskiq process test")
    prefix = f"course-{uuid4()}"
    worker_url = (
        make_url(url).set(database="missing_" + uuid4().hex).render_as_string(hide_password=False)
        if unavailable
        else url
    )
    env = {
        **os.environ,
        "COURSE_DATABASE_URL": worker_url,
        "COURSE_REDIS_URL": redis_url,
        "COURSE_REDIS_PREFIX": prefix,
        "COURSE_DEADLINE_INTERVAL": "3600",
        "COURSE_DEADLINE_RETRY_DELAY": "1",
    }
    db = PostgresDatabase(url)
    try:
        async with db.transaction() as repo:
            now = datetime.now(UTC)
            teacher, student = str(uuid4()), str(uuid4())
            admin = Catalog(repo, Actor(str(uuid4()), "admin"), now)
            course = await admin.create_course(
                {
                    "title": "Scheduled deadlines",
                    "description": "Exercise a scheduled deadline with a real worker",
                    "teacher_id": teacher,
                    "status": "ACTIVE",
                }
            )
            await admin.enroll(course["id"], student, False)
            assignment = await Catalog(repo, Actor(teacher, "professor"), now).write_assignment(
                {
                    "title": "Closed",
                    "description": "Closed",
                    "course_id": course["id"],
                    "attempts_limit": 3,
                    "date_start": "2020-01-01",
                    "date_end": "2020-01-02",
                    "materials_url": "https://example.org",
                }
            )
        worker_log = tmp_path / "worker.log"
        scheduler_log = tmp_path / "scheduler.log"
        async with Redis.from_url(redis_url) as redis:
            with ExitStack() as stack:
                worker = stack.enter_context(
                    process(
                        [
                            "worker",
                            "src.tasks:broker",
                            "--workers",
                            "1",
                            "--ack-type",
                            "when_executed",
                        ],
                        env,
                        worker_log,
                    )
                )
                scheduler = stack.enter_context(
                    process(
                        ["scheduler", "src.tasks:scheduler", "--update-interval", "1"],
                        env,
                        scheduler_log,
                    )
                )
                for _ in range(160):
                    assert worker.poll() is None, worker_log.read_text()
                    assert scheduler.poll() is None, scheduler_log.read_text()
                    if unavailable:
                        if "Maximum retries count is reached" in worker_log.read_text():
                            messages = await redis.xrange(f"{prefix}:deadlines")
                            assert len(messages) == 4
                            assert (
                                len({json.loads(row[b"data"])["task_id"] for _, row in messages})
                                == 1
                            )
                            return
                    else:
                        async with db.transaction() as repo:
                            rows = await repo.find("outcomes", assignment_id=assignment["id"])
                        if rows:
                            assert [r["status"] for r in rows] == ["NOT_COMPLETED"]
                            return
                    await asyncio.sleep(0.25)
                pytest.fail(worker_log.read_text() + scheduler_log.read_text())
    finally:
        await db.close()
