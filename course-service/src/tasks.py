from urllib.parse import quote

from sqlalchemy.exc import OperationalError
from taskiq import SmartRetryMiddleware, TaskiqEvents, TaskiqScheduler, TaskiqState
from taskiq.schedule_sources import LabelScheduleSource
from taskiq.serializers import JSONSerializer
from taskiq_redis import ListRedisScheduleSource, RedisStreamBroker

from src.config import settings
from src.infrastructure.deadline_tasks import register_deadlines
from src.infrastructure.postgres.database import PostgresDatabase

config = settings()
if not config.redis_url:
    raise RuntimeError("Set COURSE_REDIS_URL to run Taskiq")
database = PostgresDatabase(config.database_url)
broker = RedisStreamBroker(
    config.redis_url, queue_name=f"{config.redis_prefix}:deadlines", consumer_id="0", maxlen=10000
)
delayed = ListRedisScheduleSource(
    config.redis_url,
    prefix=f"{quote(config.redis_prefix, safe='')}-schedule",
    serializer=JSONSerializer(),
)
broker.with_middlewares(
    SmartRetryMiddleware(
        schedule_source=delayed,
        types_of_exceptions=[OperationalError],
        default_delay=config.deadline_retry_delay,
        use_delay_exponent=True,
    )
)
finalize_deadlines = register_deadlines(broker, database, config)
scheduler = TaskiqScheduler(broker, [LabelScheduleSource(broker), delayed])


@broker.on_event(TaskiqEvents.WORKER_SHUTDOWN)
async def close_database(_state: TaskiqState) -> None:
    await delayed.shutdown()
    await database.close()
