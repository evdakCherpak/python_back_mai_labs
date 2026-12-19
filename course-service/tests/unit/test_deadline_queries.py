from contextlib import asynccontextmanager
from datetime import UTC, datetime

from src.application.deadlines import finalize_due
from src.infrastructure.memory import MemoryDatabase


async def test_finalizing_a_class_reads_each_collection_at_most_once():
    database = MemoryDatabase()
    async with database.transaction() as repo:
        await repo.save(
            "assignments", {"id": "assignment", "course_id": "course", "date_end": "2026-10-12"}
        )
        for student in ("first", "second", "third"):
            await repo.save(
                "enrollments", {"id": student, "course_id": "course", "student_id": student}
            )

    reads = []

    class Instrumented:
        @asynccontextmanager
        async def transaction(self):
            async with database.transaction() as repo:
                find = repo.find

                async def counted(table, **filters):
                    reads.append(table)
                    return await find(table, **filters)

                repo.find = counted
                yield repo

    assert await finalize_due(Instrumented(), datetime(2026, 10, 13, tzinfo=UTC)) == 3
    assert len(reads) == len(set(reads))
