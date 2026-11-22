from contextlib import asynccontextmanager
from datetime import date, datetime

from sqlalchemy import delete, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.domain.policies import ServiceError
from src.infrastructure.postgres.models import Base


class PostgresRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def find(self, table: str, **filters: object) -> list[dict]:
        relation = Base.metadata.tables[table]
        statement = select(relation).filter_by(**filters)
        rows = (await self.session.execute(statement)).mappings()
        return [
            {
                key: value.isoformat() if isinstance(value, date) else value
                for key, value in row.items()
            }
            for row in rows
        ]

    async def save(self, table: str, row: dict) -> None:
        relation = Base.metadata.tables[table]
        values = row.copy()
        for key in ("created_at", "updated_at"):
            if key in values:
                values[key] = datetime.fromisoformat(values[key])
        for key in ("date_start", "date_end"):
            if key in values:
                values[key] = date.fromisoformat(values[key])
        statement = insert(relation).values(**values)
        await self.session.execute(
            statement.on_conflict_do_update(
                index_elements=[relation.c.id],
                set_={key: statement.excluded[key] for key in values if key != "id"},
            )
        )

    async def delete(self, table: str, id: str) -> None:
        relation = Base.metadata.tables[table]
        await self.session.execute(delete(relation).where(relation.c.id == id))


class PostgresDatabase:
    def __init__(self, url: str):
        self.engine = create_async_engine(url, pool_pre_ping=True)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)

    @asynccontextmanager
    async def transaction(self):
        try:
            async with self.sessions.begin() as session:
                await session.execute(text("SELECT pg_advisory_xact_lock(4381729)"))
                yield PostgresRepository(session)
        except IntegrityError as error:
            raise ServiceError(
                409, "DATABASE_CONFLICT", "Record conflicts with existing data"
            ) from error

    async def close(self):
        await self.engine.dispose()
