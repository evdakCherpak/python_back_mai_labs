from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="COURSE_", extra="ignore")
    title: str = "Course service"
    database_url: str = "postgresql+psycopg://localhost/course_service"
    jwt_algorithm: Literal["RS256", "HS256"] = "RS256"
    jwt_key: SecretStr = SecretStr("")
    jwt_issuer: str = "course-labs"
    jwt_audience: str = "course-service"
    webhook_key: SecretStr = SecretStr("")
    webhook_skew: int = Field(default=300, gt=0)
    max_check_runs: int = Field(default=3, ge=1)
    artifacts_url: str = "http://localhost:9000"
    redis_url: str | None = None
    redis_prefix: str = "course"
    redis_timeout: float = Field(default=2, gt=0)
    artifact_cache_enabled: bool = True
    artifact_cache_ttl: int = Field(default=60, gt=0)
    artifact_limit: int = Field(default=30, gt=0)
    artifact_window: int = Field(default=60, gt=0)
    deadline_interval: int = Field(default=60, ge=1)
    deadline_retries: int = Field(default=3, ge=0)
    deadline_retry_delay: int = Field(default=5, gt=0)
    timeout: float = Field(default=3, gt=0)
    retries: int = Field(default=2, ge=0)
    concurrency: int = Field(default=8, ge=1)
    breaker_threshold: int = Field(default=3, ge=1)
    breaker_cooldown: float = Field(default=15, gt=0)


@lru_cache
def settings() -> Settings:
    return Settings()
