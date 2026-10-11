from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="COURSE_", extra="ignore")
    title: str = "Course service"


@lru_cache
def settings() -> Settings:
    return Settings()
