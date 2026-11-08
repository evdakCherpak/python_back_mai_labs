import pytest

from src.infrastructure.memory import MemoryDatabase


async def test_transaction_rolls_back_all_changes():
    database = MemoryDatabase()
    with pytest.raises(ValueError):
        async with database.transaction() as repo:
            await repo.save("outbox", {"id": "test-command"})
            raise ValueError("Cancel operation")
    async with database.transaction() as repo:
        assert await repo.find("outbox") == []
