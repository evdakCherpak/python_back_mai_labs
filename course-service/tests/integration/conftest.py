import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import pytest
from testcontainers.community.postgres import PostgresContainer
from testcontainers.community.redis import RedisContainer


@pytest.fixture(scope="session")
def database_url():
    if url := os.getenv("COURSE_TEST_DATABASE_URL"):
        yield url
        return
    with PostgresContainer("postgres:17-alpine", driver="psycopg", password=uuid4().hex) as db:
        url = db.get_connection_url()
        subprocess.run(
            [str(Path(sys.executable).with_name("alembic")), "upgrade", "head"],
            env={**os.environ, "COURSE_DATABASE_URL": url},
            check=True,
        )
        yield url


@pytest.fixture(scope="session")
def redis_url():
    if url := os.getenv("COURSE_TEST_REDIS_URL"):
        yield url
        return
    with RedisContainer("redis:7-alpine") as cache:
        yield f"redis://{cache.get_container_host_ip()}:{cache.get_exposed_port(6379)}/0"
