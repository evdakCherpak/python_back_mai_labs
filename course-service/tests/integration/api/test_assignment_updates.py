from datetime import UTC, datetime

from fastapi.testclient import TestClient

from src.bootstrap import create_app
from src.config import Settings
from tests.support.workflow import SECRET, request, setup_course, submit


def test_teacher_can_extend_an_open_assignment_after_a_submission():
    config = Settings(
        database_url="memory", jwt_algorithm="HS256", jwt_key=SECRET, webhook_key=SECRET
    )
    with TestClient(create_app(config, clock=lambda: datetime(2026, 10, 11, tzinfo=UTC))) as client:
        _, assignment = setup_course(client)
        assert submit(client, assignment).status_code == 201
        result = request(
            client, "professor", "PATCH", f"assignments/{assignment}", {"date_end": "2026-10-14"}
        )
        assert result.status_code == 200
        assert result.json()["date_end"] == "2026-10-14"
