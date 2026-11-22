from typing import Annotated, Literal
from uuid import UUID

from fastapi import Depends, Header, Query, Request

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


class Pagination:
    def __init__(
        self,
        limit: Annotated[int, Query(ge=1, le=100)] = 10,
        offset: Annotated[int, Query(ge=0)] = 0,
        sort: Literal["created_at:asc", "created_at:desc"] = "created_at:asc",
    ):
        self.limit = limit
        self.offset = offset
        self.sort = sort

    def page(self, rows: list[dict]) -> dict:
        ordered = sorted(
            rows, key=lambda row: (row["created_at"], row["id"]), reverse=self.sort.endswith("desc")
        )
        return {
            "data": ordered[self.offset : self.offset + self.limit],
            "pagination": {"offset": self.offset, "limit": self.limit, "total": len(rows)},
        }


PageDep = Annotated[Pagination, Depends()]
