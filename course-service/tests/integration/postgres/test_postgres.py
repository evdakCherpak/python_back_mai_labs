from datetime import UTC, datetime
from uuid import uuid4

import pytest

from src.application.catalog import Catalog
from src.application.submissions import Submissions
from src.domain.policies import Actor
from src.infrastructure.postgres.database import PostgresDatabase


@pytest.fixture
async def database(database_url):
    url = database_url
    db = PostgresDatabase(url)
    yield db
    await db.close()


async def test_persistent_submission_and_command_share_transaction(database):
    teacher, student = str(uuid4()), str(uuid4())
    now = datetime.now(UTC)
    async with database.transaction() as repo:
        admin = Catalog(repo, Actor(str(uuid4()), "admin"), now)
        course = await admin.create_course(
            {
                "teacher_id": teacher,
                "status": "ACTIVE",
                "title": "Course for database tests",
                "description": "A transactional PostgreSQL integration test course",
            }
        )
        await admin.enroll(course["id"], student, False)
        professor = Catalog(repo, Actor(teacher, "professor"), now)
        assignment = await professor.write_assignment(
            {
                "course_id": course["id"],
                "attempts_limit": 3,
                "title": "Migration test",
                "description": "Exercise durable writes",
                "materials_url": "https://example.org/material",
                "date_start": "2020-01-01",
                "date_end": "2099-12-31",
            }
        )
    values = {
        "assignment_id": assignment["id"],
        "revision": "a" * 40,
        "repository_url": "https://example.org/repository",
    }
    with pytest.raises(RuntimeError):
        async with database.transaction() as repo:
            attempt = await Submissions(Catalog(repo, Actor(student, "student"), now)).submit(
                values
            )
            raise RuntimeError("Roll back submission")
    async with database.transaction() as repo:
        assert not await repo.find("submissions", id=attempt["id"])
        assert all(
            m["payload"]["submission_id"] != attempt["id"] for m in await repo.find("outbox")
        )
        saved = await Submissions(Catalog(repo, Actor(student, "student"), now)).submit(values)
    async with database.transaction() as repo:
        assert (await repo.find("submissions", id=saved["id"]))[0]["revision"] == "a" * 40
        assert any(m["payload"]["run_id"] == saved["run_id"] for m in await repo.find("outbox"))
