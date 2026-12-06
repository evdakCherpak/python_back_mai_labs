import asyncio
from time import monotonic

import httpx
from pydantic import HttpUrl, TypeAdapter, ValidationError

from src.core.config import Settings
from src.domain.policies import ServiceError


class Artifacts:
    def __init__(self, client: httpx.AsyncClient, config: Settings):
        self.client = client
        self.config = config
        self.slots = asyncio.Semaphore(config.concurrency)
        self.failures = 0
        self.open_until = 0.0

    async def links(self, submission_id: str) -> list[str]:
        error = ServiceError(503, "ARTIFACTS_UNAVAILABLE", "Artifact service unavailable")
        try:
            async with asyncio.timeout(self.config.timeout), self.slots:
                if monotonic() < self.open_until:
                    raise error
                return await self._read(submission_id)
        except (TimeoutError, httpx.HTTPError, ValidationError, ValueError) as cause:
            self.failures += 1
            if self.failures >= self.config.breaker_threshold:
                self.open_until = monotonic() + self.config.breaker_cooldown
            raise error from cause

    async def _read(self, id: str) -> list[str]:
        url = f"{self.config.artifacts_url.rstrip('/')}/submissions/{id}/artifacts"
        for attempt in range(self.config.retries + 1):
            try:
                response = await self.client.get(url, timeout=self.config.timeout)
                response.raise_for_status()
                links = TypeAdapter(list[HttpUrl]).validate_python(response.json())
                self.failures = 0
                return [str(link) for link in links]
            except httpx.HTTPStatusError as failure:
                if failure.response.status_code < 500 or attempt == self.config.retries:
                    raise
            except httpx.TransportError:
                if attempt == self.config.retries:
                    raise
            await asyncio.sleep(min(0.05 * 2**attempt, 1))
        raise RuntimeError("Invalid retry configuration")
