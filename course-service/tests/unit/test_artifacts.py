import asyncio

import httpx
import pytest

from src.config import Settings
from src.domain.policies import ServiceError
from src.infrastructure.artifacts import Artifacts


async def test_bulkhead_bounds_concurrency_and_retries():
    active = peak = count = 0

    async def remote(request):
        nonlocal active, peak, count
        active += 1
        peak = max(active, peak)
        count += 1
        fail = count == 1
        await asyncio.sleep(0.01)
        active -= 1
        return (
            httpx.Response(503)
            if fail
            else httpx.Response(200, json=["https://example.org/report"])
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(remote)) as client:
        reader = Artifacts(client, Settings(concurrency=2, retries=1))
        results = await asyncio.gather(*(reader.links(str(i)) for i in range(5)))
        assert all(r == ["https://example.org/report"] for r in results)
        assert peak == 2
        assert count == 6


async def test_breaker_stops_requests_after_failure():
    calls = []

    async def remote(request):
        calls.append(request)
        raise httpx.ReadTimeout("Timed out")

    async with httpx.AsyncClient(transport=httpx.MockTransport(remote)) as client:
        reader = Artifacts(client, Settings(retries=0, breaker_threshold=1))
        for _ in range(2):
            with pytest.raises(ServiceError) as error:
                await reader.links("attempt")
            assert error.value.status == 503
        assert len(calls) == 1
