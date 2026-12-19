from datetime import UTC, datetime

import pytest

from src.application.catalog import Catalog
from src.application.deadlines import finalize_due
from src.application.submissions import Submissions
from src.domain.policies import Actor
from src.infrastructure.memory import MemoryDatabase


@pytest.mark.parametrize("manual", [False, True], ids=["automatic", "manual"])
@pytest.mark.parametrize("worker_first", [False, True], ids=["selection-first", "worker-first"])
async def test_final_selection_survives_both_entry_points(manual, worker_first):
    database = MemoryDatabase()
    deadline_day = datetime(2026, 10, 12, 12, tzinfo=UTC)
    next_day = datetime(2026, 10, 13, tzinfo=UTC)
    identity = {"assignment_id": "assignment", "student_id": "student"}
    first = dict(
        identity, id="first", number=1, status="COMPLETED", mark=60, created_at="2026-10-11"
    )
    second = dict(identity, id="second", number=2, status="PROCESSING", created_at="2026-10-12")
    student = Actor("student", "student")

    async with database.transaction() as repo:
        await repo.save("courses", {"id": "course", "status": "ACTIVE", "teacher_id": "teacher"})
        await repo.save(
            "assignments", {"id": "assignment", "course_id": "course", "date_end": "2026-10-12"}
        )
        await repo.save(
            "enrollments", {"id": "enrollment", "course_id": "course", "student_id": "student"}
        )
        await repo.save("submissions", first)
        await repo.save("submissions", second)
        if manual:
            submissions = Submissions(Catalog(repo, student, deadline_day))
            await submissions.choose("assignment", "first")
            assert await submissions.selection("assignment", "student") == {
                "status": "SELECTED",
                "submission_id": "first",
            }

    async def selection():
        async with database.transaction() as repo:
            return await Submissions(Catalog(repo, student, next_day)).selection(
                "assignment", "student"
            )

    if worker_first:
        assert await finalize_due(database, next_day) == int(manual)
    if manual:
        assert await selection() == {"status": "SELECTED", "submission_id": "first"}
    else:
        assert await selection() == {"status": "PENDING", "submission_id": None}
    assert await finalize_due(database, next_day) == 0

    async with database.transaction() as repo:
        await repo.save("submissions", {**second, "status": "COMPLETED", "mark": 95})
    if worker_first:
        assert await finalize_due(database, next_day) == int(not manual)
    assert await selection() == {
        "status": "SELECTED",
        "submission_id": "first" if manual else "second",
    }
    assert await finalize_due(database, next_day) == 0
