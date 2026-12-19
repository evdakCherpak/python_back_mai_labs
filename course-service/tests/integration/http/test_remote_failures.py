import os
import socket
import subprocess
import sys
import time
from contextlib import contextmanager

import httpx
import pytest

from src.config import Settings
from src.domain.policies import ServiceError
from src.infrastructure.artifacts import Artifacts


@contextmanager
def unstable_server():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        listener.listen()
        process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "tests.fixtures.unstable:app",
                "--fd",
                str(listener.fileno()),
            ],
            pass_fds=(listener.fileno(),),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env={**os.environ, "PYTHONUNBUFFERED": "1"},
        )
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(100):
            if process.poll() is not None:
                raise RuntimeError("Test server exited during startup")
            try:
                httpx.get(base, timeout=0.1).raise_for_status()
                break
            except httpx.TransportError:
                time.sleep(0.02)
        yield base
    finally:
        if process.poll() is None:
            process.terminate()
        try:
            process.wait(3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


@pytest.mark.parametrize(
    "query",
    [
        "status_code=503",
        "delay=1",
        "broken_content=true",
        "broken_stream=true",
        "bet_on_fail=1",
        "shutdown=true",
    ],
)
async def test_real_transport_failures_are_reported_as_unavailable(query):
    with unstable_server() as base:

        async def route_request(request):
            request.url = httpx.URL(f"{base}/?{query}")

        async with httpx.AsyncClient(event_hooks={"request": [route_request]}) as client:
            adapter = Artifacts(client, Settings(artifacts_url=base, timeout=0.25, retries=0))
            with pytest.raises(ServiceError) as error:
                await adapter.links("submission")
            assert error.value.code == "ARTIFACTS_UNAVAILABLE"
