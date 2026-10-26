from datetime import datetime
from uuid import uuid4

from src.application.ports import Repository
from src.domain.policies import require


async def fetch(repo: Repository, table: str, id: str) -> dict:
    rows = await repo.find(table, id=id)
    require(bool(rows), 404, "RESOURCE_NOT_FOUND", "Resource not found")
    return rows[0]


def record(values: dict, now: datetime) -> dict:
    timestamp = now.isoformat()
    return {**values, "id": str(uuid4()), "created_at": timestamp, "updated_at": timestamp}


async def change(repo: Repository, table: str, row: dict, values: dict, now: datetime) -> dict:
    require(
        all(v is not None for v in values.values()), 422, "INVALID_FIELD", "Field cannot be null"
    )
    updated = {**row, **values, "updated_at": now.isoformat()}
    await repo.save(table, updated)
    return updated
