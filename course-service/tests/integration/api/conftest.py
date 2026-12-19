from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from src.bootstrap import create_app
from src.config import Settings
from tests.support.workflow import SECRET


@pytest.fixture
def scenario():
    now = [datetime(2026, 10, 11, 12, tzinfo=UTC)]
    settings = Settings(
        database_url="memory", jwt_algorithm="HS256", jwt_key=SECRET, webhook_key=SECRET
    )
    with TestClient(create_app(settings, clock=lambda: now[0])) as client:
        yield client, now
