from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from src.bootstrap import create_app
from src.config import Settings
from tests.support.workflow import SECRET
from tests.support.workflow import verify_selection_and_final_grade as run_workflow


@pytest.mark.parametrize("explicit", [True, False])
def test_review_against_postgres(explicit, database_url):
    url = database_url
    now = [datetime(2026, 10, 11, 12, tzinfo=UTC)]
    config = Settings(database_url=url, jwt_algorithm="HS256", jwt_key=SECRET, webhook_key=SECRET)
    with TestClient(create_app(config, clock=lambda: now[0])) as client:
        run_workflow((client, now), explicit)
