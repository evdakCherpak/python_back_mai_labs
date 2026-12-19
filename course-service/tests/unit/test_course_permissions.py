from datetime import UTC, datetime

import pytest

from src.application.catalog import Catalog
from src.domain.policies import Actor, ServiceError
from src.infrastructure.memory import MemoryDatabase


@pytest.mark.parametrize(
    ("actor", "change"),
    [
        (Actor("other-teacher", "professor"), {"title": "Another course title"}),
        (Actor("assigned-teacher", "professor"), {"teacher_id": "other-teacher"}),
        (Actor("enrolled-student", "student"), {"status": "CLOSED"}),
    ],
)
async def test_course_edits_require_appropriate_role_and_assignment(actor, change):
    database = MemoryDatabase()
    course = {"id": "course", "status": "ACTIVE", "teacher_id": "assigned-teacher"}
    async with database.transaction() as repo:
        await repo.save("courses", course)
        await repo.save(
            "enrollments",
            {"id": "enrollment", "course_id": "course", "student_id": "enrolled-student"},
        )
        catalog = Catalog(repo, actor, datetime.now(UTC))
        with pytest.raises(ServiceError) as denied:
            await catalog.update_course("course", change)
        assert denied.value.status == 403
        assert await repo.find("courses", id="course") == [course]
