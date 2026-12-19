import logging
from collections.abc import Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime

import httpx
from fastapi import FastAPI
from pydantic import BaseModel
from redis.asyncio import Redis

from src.config import Settings
from src.infrastructure.artifacts import Artifacts
from src.infrastructure.memory import MemoryDatabase
from src.infrastructure.postgres.database import PostgresDatabase
from src.infrastructure.redis_artifacts import RedisArtifactCache, RedisRateLimiter
from src.infrastructure.signatures import HmacVerifier
from src.web.contract import publish_contract
from src.web.errors import install_errors
from src.web.routers import catalog, submissions, webhook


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
            redis = (
                Redis.from_url(
                    config.redis_url,
                    socket_timeout=config.redis_timeout,
                    socket_connect_timeout=config.redis_timeout,
                )
                if config.redis_url
                else None
            )
            app.state.cache = (
                RedisArtifactCache(redis, config)
                if redis is not None and config.artifact_cache_enabled
                else None
            )
            app.state.limiter = RedisRateLimiter(redis, config) if redis is not None else None
            try:
                yield
            finally:
                if redis is not None:
                    await redis.aclose()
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
