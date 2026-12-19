from typing import Annotated, Literal

from fastapi import Depends, Query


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
