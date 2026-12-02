"""Runtime configuration for SentinelAI."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()


class Settings(BaseSettings):
    """Validated application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = Field(default="SentinelAI")
    app_version: str = Field(default="1.0.0")
    environment: str = Field(default="local")
    debug: bool = Field(default=False)

    api_v1_prefix: str = Field(default="/api/v1")
    cors_origins: list[str] = Field(default_factory=list)

    project_root: Path = Field(default=Path(__file__).resolve().parents[4])
    logs_dir: Path = Field(default=Path(__file__).resolve().parents[4] / "logs")

    database_url: str = Field(default="postgresql+asyncpg://sentinel:sentinel@localhost:5432/sentinelai")
    database_echo: bool = Field(default=False)
    redis_url: str = Field(default="redis://localhost:6379/0")

    jwt_secret_key: str = Field(default="change-me-in-production")
    jwt_algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=15)
    refresh_token_expire_days: int = Field(default=7)

    bcrypt_rounds: int = Field(default=12)
    default_admin_email: str | None = Field(default=None)
    default_admin_password: str | None = Field(default=None)

    log_level: str = Field(default="INFO")
    log_file_max_bytes: int = Field(default=10_485_760)
    log_file_backup_count: int = Field(default=10)

    rate_limit_enabled: bool = Field(default=False)
    rate_limit_requests: int = Field(default=100)
    rate_limit_window_seconds: int = Field(default=60)

    ai_api_key: str = Field(default="change-me-in-production")
    ai_worker_timeout_seconds: int = Field(default=90)
    ai_batch_max_size: int = Field(default=500)
    ai_snapshot_root: Path = Field(default=Path(__file__).resolve().parents[4] / "logs" / "ai" / "snapshots")
    ai_video_root: Path = Field(default=Path(__file__).resolve().parents[4] / "logs" / "ai" / "videos")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Any) -> list[str]:
        if value in (None, "", []):
            return []
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        if isinstance(value, list):
            return [str(origin).strip() for origin in value if str(origin).strip()]
        raise TypeError("cors_origins must be a comma-separated string or list of strings")

    @field_validator("environment")
    @classmethod
    def normalize_environment(cls, value: str) -> str:
        normalized = value.strip().lower()
        allowed_values = {"local", "development", "staging", "production", "test"}
        if normalized not in allowed_values:
            raise ValueError(f"environment must be one of {sorted(allowed_values)}")
        return normalized

    def validate_production_secrets(self) -> None:
        """Ensure unsafe defaults are not used in production deployments."""

        if self.environment == "production" and self.jwt_secret_key == "change-me-in-production":
            raise ValueError("JWT_SECRET_KEY must be set in production")
        if self.environment == "production" and self.ai_api_key == "change-me-in-production":
            raise ValueError("AI_API_KEY must be set in production")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached settings instance."""

    settings = Settings()
    settings.validate_production_secrets()
    settings.logs_dir.mkdir(parents=True, exist_ok=True)
    settings.ai_snapshot_root.mkdir(parents=True, exist_ok=True)
    settings.ai_video_root.mkdir(parents=True, exist_ok=True)
    return settings
