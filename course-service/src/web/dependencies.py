from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, Request

from src.application.catalog import Catalog
from src.application.submissions import Submissions
from src.web.security import Principal


async def catalog(request: Request, principal: Principal):
    async with request.app.state.database.transaction() as repo:
        yield Catalog(repo, principal, request.app.state.clock())


def submissions(service: Annotated[Catalog, Depends(catalog, scope="function")]) -> Submissions:
    return Submissions(service)


CatalogDep = Annotated[Catalog, Depends(catalog, scope="function")]
AttemptsDep = Annotated[Submissions, Depends(submissions, scope="function")]
Key = Annotated[UUID, Header(alias="Idempotency-Key")]
