from datetime import UTC, datetime

from src.application.deadlines import finalize_due
from src.infrastructure.memory import MemoryDatabase


async def test_deadline_worker_records_missing_work_once():
    database = MemoryDatabase()
    async with database.transaction() as repo:
        await repo.save(
            "assignments", {"id": "assignment", "course_id": "course", "date_end": "2026-10-12"}
        )
        await repo.save(
            "enrollments", {"id": "enrollment", "course_id": "course", "student_id": "student"}
        )
    assert await finalize_due(database, datetime(2026, 10, 12, 20, 59, tzinfo=UTC)) == 0
    assert await finalize_due(database, datetime(2026, 10, 12, 21, tzinfo=UTC)) == 1
    assert await finalize_due(database, datetime(2026, 10, 13, tzinfo=UTC)) == 0
    async with database.transaction() as repo:
        assert (await repo.find("outcomes"))[0]["status"] == "NOT_COMPLETED"
