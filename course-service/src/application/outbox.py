from src.application.ports import Publisher, UnitOfWork


async def dispatch(database: UnitOfWork, publisher: Publisher, limit: int = 50) -> int:
    delivered = 0
    async with database.transaction() as repo:
        pending = await repo.find("outbox", sent=False)
    for message in pending[:limit]:
        await publisher.publish(message)
        async with database.transaction() as repo:
            current = await repo.find("outbox", id=message["id"])
            if current and not current[0]["sent"]:
                await repo.save("outbox", {**current[0], "sent": True})
                delivered += 1
    return delivered
