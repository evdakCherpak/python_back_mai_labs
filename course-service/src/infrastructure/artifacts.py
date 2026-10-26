import asyncio

import httpx

from src.core.config import Settings
from src.domain.policies import ServiceError


class Artifacts:
    def __init__(self, client: httpx.AsyncClient, config: Settings):
        self.client = client
        self.config = config
        self.slots = asyncio.Semaphore(config.concurrency)

    async def links(self, submission_id: str) -> list[str]:
        url = f"{self.config.artifacts_url.rstrip('/')}/submissions/{submission_id}/artifacts"
        try:
            async with asyncio.timeout(self.config.timeout), self.slots:
                response = await self.client.get(url)
                response.raise_for_status()
                return response.json()
        except (TimeoutError, httpx.HTTPError, ValueError) as cause:
            raise ServiceError(
                503, "ARTIFACTS_UNAVAILABLE", "Artifact service unavailable"
            ) from cause
