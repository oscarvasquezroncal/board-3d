from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="NEONBOARD_",
        extra="ignore",
        case_sensitive=False,
        protected_namespaces=(),
    )

    version: str = "0.3.0"
    host: str = "127.0.0.1"
    port: int = 8000
    fullscreen: bool = True
    log_level: str = "INFO"
    log_path: Path = Path("logs/neonboard.log")
    shape_recognition_debounce_ms: int = 250


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


__all__ = ["Settings", "get_settings"]
