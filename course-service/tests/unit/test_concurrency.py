import asyncio
from datetime import UTC, datetime

from src.application.catalog import Catalog
from src.application.submissions import Submissions
from src.domain.policies import Actor, ServiceError
from src.infrastructure.memory import MemoryDatabase


async def test_concurrent_submissions_respect_limit():
    db = MemoryDatabase()
    now = datetime.now(UTC)
    async with db.transaction() as repo:
        await repo.save("courses", {"id": "course", "status": "ACTIVE", "teacher_id": "teacher"})
        await repo.save(
            "enrollments", {"id": "enrollment", "course_id": "course", "student_id": "student"}
        )
        await repo.save(
            "assignments",
            {
                "id": "assignment",
                "course_id": "course",
                "date_start": "2020-01-01",
                "date_end": "2099-12-31",
                "attempts_limit": 3,
            },
        )

    async def submit():
        async with db.transaction() as repo:
            service = Submissions(Catalog(repo, Actor("student", "student"), now))
            await asyncio.sleep(0.001)
            return await service.submit(
                {
                    "assignment_id": "assignment",
                    "repository_url": "https://example.org/repo",
                    "revision": "a" * 40,
                }
            )

    results = await asyncio.gather(*(submit() for _ in range(12)), return_exceptions=True)
    assert sum(isinstance(result, dict) for result in results) == 3
    assert (
        sum(
            isinstance(result, ServiceError) and result.code == "ATTEMPT_LIMIT"
            for result in results
        )
        == 9
    )
    async with db.transaction() as repo:
        assert len(await repo.find("outbox")) == 3
