import json
import logging
from urllib.parse import urlsplit

from redis.asyncio import Redis
from redis.exceptions import RedisError

from src.config import Settings
from src.domain.policies import RateLimitExceeded, ServiceError

logger = logging.getLogger(__name__)
_WINDOW = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
if count > tonumber(ARGV[2]) then return redis.call('TTL', KEYS[1]) end
return -1
"""


class RedisRateLimiter:
    def __init__(self, redis: Redis, config: Settings):
        self.redis = redis
        self.config = config

    async def check(self, user_id: str) -> None:
        key = f"{self.config.redis_prefix}:limit:artifacts:{user_id}"
        try:
            delay = await self.redis.eval(
                _WINDOW, 1, key, self.config.artifact_window, self.config.artifact_limit
            )
        except RedisError as error:
            raise ServiceError(503, "LIMITER_UNAVAILABLE", "Rate limiter unavailable") from error
        if delay >= 0:
            raise RateLimitExceeded(max(1, delay))


class RedisArtifactCache:
    def __init__(self, redis: Redis, config: Settings):
        self.redis = redis
        self.prefix = config.redis_prefix
        self.ttl = config.artifact_cache_ttl

    def key(self, submission: str, run: str, status: str) -> str:
        return f"{self.prefix}:artifacts:{submission}:{run}:{status}"

    async def get(self, submission: str, run: str, status: str) -> list[str] | None:
        try:
            value = await self.redis.get(self.key(submission, run, status))
            if value is not None:
                links = json.loads(value)
                if isinstance(links, list) and all(isinstance(link, str) for link in links):
                    return links
        except (RedisError, ValueError):
            logger.warning("Artifact cache read failed")
        return None

    async def put(self, submission: str, run: str, status: str, links: list[str]) -> None:
        if not links or any(urlsplit(link).query for link in links):
            return
        try:
            await self.redis.set(self.key(submission, run, status), json.dumps(links), ex=self.ttl)
        except RedisError:
            logger.warning("Artifact cache write failed")

    async def invalidate(self, submission: str, run: str) -> None:
        states = ("SUBMITTED", "PROCESSING", "COMPLETED", "FAILED")
        try:
            await self.redis.delete(*(self.key(submission, run, state) for state in states))
        except RedisError:
            logger.warning("Artifact cache invalidation failed")
