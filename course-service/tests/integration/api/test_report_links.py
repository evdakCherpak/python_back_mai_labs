from datetime import UTC, datetime
from uuid import uuid4

from fastapi.testclient import TestClient

from src.bootstrap import create_app
from src.config import Settings
from tests.support.workflow import SECRET, event, request, setup_course, submit


def test_signed_completion_exposes_report_links_to_the_owner():
    config = Settings(
        _env_file=None,
        database_url="memory",
        redis_url=None,
        jwt_algorithm="HS256",
        jwt_key=SECRET,
        webhook_key=SECRET,
    )
    with TestClient(create_app(config, clock=lambda: datetime(2026, 10, 11, tzinfo=UTC))) as client:
        _, assignment = setup_course(client)
        attempt = submit(client, assignment).json()
        links = ["https://example.org/reports/check"]
        body = {
            "event_id": str(uuid4()),
            "submission_id": attempt["id"],
            "run_id": attempt["run_id"],
            "status": "COMPLETED",
            "mark": 85,
            "verdict": "PASSED",
            "artifact_urls": links,
        }
        assert event(client, body).status_code == 204
        path = f"submissions/{attempt['id']}/artifacts"
        assert request(client, "other", "GET", path).status_code == 403
        assert request(client, "student", "GET", path).json() == links
