import pytest

from src.application.outbox import dispatch
from src.infrastructure.memory import MemoryDatabase


async def test_failed_delivery_can_be_retried_with_same_message_id():
    database = MemoryDatabase()
    async with database.transaction() as repo:
        await repo.save(
            "outbox",
            {"id": "message", "topic": "code-checks.command", "payload": {}, "sent": False},
        )

    class Receiver:
        def __init__(self):
            self.deliveries = []

        async def publish(self, message):
            self.deliveries.append(message["id"])
            if len(self.deliveries) == 1:
                raise TimeoutError("Delivery timed out")

    receiver = Receiver()
    with pytest.raises(TimeoutError):
        await dispatch(database, receiver)
    assert await dispatch(database, receiver) == 1
    assert await dispatch(database, receiver) == 0
    assert receiver.deliveries == ["message", "message"]
