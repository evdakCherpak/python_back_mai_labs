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


async def test_read_payload_is_detached_after_commit():
    database = MemoryDatabase()
    async with database.transaction() as repo:
        await repo.save("outbox", {"id": "command", "payload": {"revision": "a"}})
    async with database.transaction() as repo:
        (command,) = await repo.find("outbox", id="command")
    command["payload"]["revision"] = "b"
    async with database.transaction() as repo:
        (stored,) = await repo.find("outbox", id="command")
        assert stored["payload"]["revision"] == "a"


async def test_saved_payload_is_detached_from_input():
    database = MemoryDatabase()
    command = {"id": "command", "payload": {"revision": "a"}}
    async with database.transaction() as repo:
        await repo.save("outbox", command)
    command["payload"]["revision"] = "b"
    async with database.transaction() as repo:
        (stored,) = await repo.find("outbox", id="command")
        assert stored["payload"]["revision"] == "a"
