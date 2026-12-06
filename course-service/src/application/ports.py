from contextlib import AbstractAsyncContextManager
from typing import Protocol


class Repository(Protocol):
    async def find(self, table: str, **filters: object) -> list[dict]: ...
    async def save(self, table: str, row: dict) -> None: ...
    async def delete(self, table: str, id: str) -> None: ...


class UnitOfWork(Protocol):
    def transaction(self) -> AbstractAsyncContextManager[Repository]: ...


class ArtifactReader(Protocol):
    async def links(self, submission_id: str) -> list[str]: ...


class Publisher(Protocol):
    async def publish(self, message: dict) -> None: ...


class SignatureVerifier(Protocol):
    def check(self, body: bytes, timestamp: int, signature: str) -> None: ...
