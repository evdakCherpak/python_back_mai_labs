import asyncio
from collections import defaultdict
from contextlib import asynccontextmanager
from copy import deepcopy


class MemoryRepository:
    def __init__(self, tables):
        self.tables = tables

    async def find(self, table, **filters):
        return [
            deepcopy(row)
            for row in self.tables[table].values()
            if all(row.get(key) == value for key, value in filters.items())
        ]

    async def save(self, table, row):
        self.tables[table][row["id"]] = deepcopy(row)

    async def delete(self, table, id):
        self.tables[table].pop(id, None)


class MemoryDatabase:
    def __init__(self):
        self.tables: defaultdict[str, dict[str, dict]] = defaultdict(dict)
        self.lock = asyncio.Lock()

    @asynccontextmanager
    async def transaction(self):
        async with self.lock:
            pending = deepcopy(self.tables)
            yield MemoryRepository(pending)
            self.tables = pending
