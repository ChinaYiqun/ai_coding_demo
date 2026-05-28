"""Configuration loaded from app/.env (one level above backend)."""
from __future__ import annotations

from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


# backend/app/config.py -> backend/ -> app/
_APP_ENV = Path(__file__).resolve().parent.parent.parent / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_APP_ENV) if _APP_ENV.exists() else None,
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_base_url: str = Field(default="https://api.openai.com/v1", alias="OPENAI_BASE_URL")
    openai_model: str = Field(default="gpt-4o-mini", alias="OPENAI_MODEL")
    github_token: str = Field(default="", alias="GITHUB_TOKEN")

    cors_origins: List[str] = Field(
        default_factory=lambda: [
            "http://localhost:7000",
            "http://127.0.0.1:7000",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ]
    )

    request_timeout: float = 30.0


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reset_settings() -> None:
    """Test helper."""
    global _settings
    _settings = None
