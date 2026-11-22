import asyncio
import logging
from collections.abc import Callable
from datetime import datetime

from sqlalchemy.exc import OperationalError

from src.application.deadlines import finalize_due
from src.application.ports import UnitOfWork


async def monitor(database: UnitOfWork, clock: Callable[[], datetime], interval: float) -> None:
    while True:
        try:
            await finalize_due(database, clock())
        except OperationalError:
            logging.getLogger(__name__).warning("Deadline database unavailable")
        await asyncio.sleep(interval)
