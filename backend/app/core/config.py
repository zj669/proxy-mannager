from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Proxy Manager"
    database_url: str = "sqlite:///./data/proxy_manager.db"
    public_base_url: str = ""
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", env_prefix="PROXY_MANAGER_", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
