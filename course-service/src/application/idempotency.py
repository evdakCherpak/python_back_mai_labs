from collections.abc import Awaitable, Callable
from uuid import UUID

from src.application.catalog import Catalog
from src.domain.policies import require


async def once(
    service: Catalog, key: UUID, operation: str, values: dict, execute: Callable[[], Awaitable]
) -> object:
    identifier = f"{service.actor.id}:{key}"
    repo = service.repo
    previous = await repo.find("requests", id=identifier)
    if previous:
        saved = previous[0]
        require(
            saved["operation"] == operation and saved["payload"] == values,
            409,
            "IDEMPOTENCY_CONFLICT",
            "Idempotency key already used",
        )
        return saved["response"]
    result = await execute()
    await repo.save(
        "requests",
        {"id": identifier, "operation": operation, "payload": values, "response": result},
    )
    return result
