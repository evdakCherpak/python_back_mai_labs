from datetime import UTC, datetime

from taskiq import AsyncBroker

from src.application.deadlines import finalize_due
from src.application.ports import UnitOfWork
from src.config import Settings


def register_deadlines(broker: AsyncBroker, database: UnitOfWork, config: Settings):
    @broker.task(
        task_name="course.finalize_deadlines",
        schedule=[{"interval": config.deadline_interval, "schedule_id": "course-deadlines"}],
        retry_on_error=True,
        max_retries=config.deadline_retries + 1,
    )
    async def finalize_deadlines() -> int:
        return await finalize_due(database, datetime.now(UTC))

    return finalize_deadlines
