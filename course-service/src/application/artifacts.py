from datetime import datetime

from src.application.catalog import Catalog
from src.application.ports import ArtifactReader, UnitOfWork
from src.application.submissions import Submissions
from src.domain.policies import Actor


async def artifact_links(
    database: UnitOfWork,
    reader: ArtifactReader,
    principal: Actor,
    now: datetime,
    submission_id: str,
) -> list[str]:
    async with database.transaction() as repo:
        attempts = Submissions(Catalog(repo, principal, now))
        reported = await attempts.reported_artifacts(submission_id)
    if reported is not None:
        return reported
    return await reader.links(submission_id)
