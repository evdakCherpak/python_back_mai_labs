import os
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from src.core.config import Settings
from src.web.app import create_app
from tests.test_workflow import SECRET
from tests.test_workflow import test_selection_and_final_grade as run_workflow


@pytest.mark.parametrize("explicit", [True, False])
def test_review_against_postgres(explicit):
    url = os.getenv("COURSE_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set COURSE_TEST_DATABASE_URL to run the PostgreSQL workflow")
    now = [datetime(2026, 10, 11, 12, tzinfo=UTC)]
    config = Settings(database_url=url, jwt_algorithm="HS256", jwt_key=SECRET, webhook_key=SECRET)
    with TestClient(create_app(config, clock=lambda: now[0])) as client:
        run_workflow((client, now), explicit)
