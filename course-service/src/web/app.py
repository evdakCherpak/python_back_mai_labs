import asyncio
import logging
from collections.abc import Callable
from contextlib import asynccontextmanager, suppress
from datetime import UTC, datetime

import httpx
from fastapi import FastAPI
from pydantic import BaseModel

from src.core.config import Settings
from src.infrastructure.artifacts import Artifacts
from src.infrastructure.deadline_worker import monitor
from src.infrastructure.memory import MemoryDatabase
from src.infrastructure.postgres.database import PostgresDatabase
from src.infrastructure.signatures import HmacVerifier
from src.web import catalog, submissions, webhook
from src.web.contract import publish_contract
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
            task = (
                asyncio.create_task(monitor(database, clock, config.deadline_interval))
                if isinstance(database, PostgresDatabase)
                else None
            )
            try:
                yield
            finally:
                if task:
                    task.cancel()
                    with suppress(asyncio.CancelledError):
                        await task
                if isinstance(database, PostgresDatabase):
                    await database.close()
        logger.info("Stopping course service")

    app = FastAPI(title=config.title, lifespan=lifespan)
    app.state.verifier = HmacVerifier(config.webhook_key.get_secret_value(), config.webhook_skew)
    app.state.config = config
    app.state.clock = clock
    database = (
        MemoryDatabase()
        if config.database_url == "memory"
        else PostgresDatabase(config.database_url)
    )
    app.state.database = database
    install_errors(app)
    for router in (catalog.router, submissions.router, webhook.router):
        app.include_router(router)

    @app.get("/service", tags=["service"])
    def service_info() -> ServiceInfo:
        return ServiceInfo()

    publish_contract(app)
    return app
