from taskiq import InMemoryBroker

from src.config import Settings
from src.infrastructure.deadline_tasks import register_deadlines
from src.infrastructure.memory import MemoryDatabase


async def test_taskiq_redelivery_without_external_services():
    db = MemoryDatabase()
    async with db.transaction() as repo:
        await repo.save("assignments", {"id": "a", "course_id": "c", "date_end": "2020-01-01"})
        await repo.save("enrollments", {"id": "e", "course_id": "c", "student_id": "s"})
    broker = InMemoryBroker()
    task = register_deadlines(broker, db, Settings())
    await broker.startup()
    try:
        for expected in [1, 0]:
            result = await (await task.kiq()).wait_result(timeout=5)
            assert result.return_value == expected
    finally:
        await broker.shutdown()


