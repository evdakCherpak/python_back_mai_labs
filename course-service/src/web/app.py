import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel

from src.core.config import Settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger = logging.getLogger(__name__)
    logger.info("Starting course service")
    yield
    logger.info("Stopping course service")


class ServiceInfo(BaseModel):
    healthy: bool = True


def create_app(config: Settings) -> FastAPI:
    app = FastAPI(title=config.title, lifespan=lifespan)

    @app.get("/service", tags=["service"])
    def service_info() -> ServiceInfo:
        return ServiceInfo()

    return app
