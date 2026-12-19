from dataclasses import dataclass
from datetime import datetime

from src.application.catalog import Catalog
from src.application.ports import ArtifactCache, ArtifactReader, RateLimiter, UnitOfWork
from src.application.submissions import Submissions
from src.domain.policies import Actor


@dataclass
class ReadArtifacts:
    database: UnitOfWork
    reader: ArtifactReader
    cache: ArtifactCache | None
    limiter: RateLimiter | None

    async def links(self, principal: Actor, now: datetime, submission_id: str) -> list[str]:
        async with self.database.transaction() as repo:
            attempts = Submissions(Catalog(repo, principal, now))
            run = await attempts.artifact_run(submission_id)
        if self.limiter is not None:
            await self.limiter.check(principal.id)
        reported = run.get("artifact_urls")
        if reported is not None:
            return reported
        key = (submission_id, run["id"], run["status"])
        if self.cache is not None:
            cached = await self.cache.get(*key)
            if cached is not None:
                return cached
        links = await self.reader.links(submission_id)
        if self.cache is not None:
            await self.cache.put(*key, links)
        return links
