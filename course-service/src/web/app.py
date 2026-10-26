import logging
from collections.abc import Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime

import httpx
from fastapi import FastAPI
from pydantic import BaseModel

from src.core.config import Settings
from src.infrastructure.artifacts import Artifacts
from src.infrastructure.memory import MemoryDatabase
from src.web import catalog, submissions, webhook
from src.web.errors import install_errors


class ServiceInfo(BaseModel):
    healthy: bool = True


def create_app(
    config: Settings, clock: Callable[[], datetime] = lambda: datetime.now(UTC)
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        logger = logging.getLogger(__name__)
        logger.info("Starting course service")
        async with httpx.AsyncClient() as client:
            app.state.artifacts = Artifacts(client, config)
            yield
        logger.info("Stopping course service")

    app = FastAPI(title=config.title, lifespan=lifespan)
    app.state.config = config
    app.state.clock = clock
    app.state.database = MemoryDatabase()
    install_errors(app)
    for router in (catalog.router, submissions.router, webhook.router):
        app.include_router(router)

    @app.get("/service", tags=["service"])
    def service_info() -> ServiceInfo:
        return ServiceInfo()

    return app
