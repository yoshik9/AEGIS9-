"""
AEGIS Configuration
-------------------
All runtime configuration is pulled from environment variables (or a .env file).
Uses Pydantic BaseSettings so every value is typed, validated, and documented.
"""

from functools import lru_cache
from pydantic import Field, PostgresDsn, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ────────────────────────────────────────────────────────────
    app_name: str = Field(default="AEGIS", description="Human-readable service name")
    app_version: str = Field(default="0.1.0")
    environment: str = Field(default="development", description="development | staging | production")
    debug: bool = Field(default=False)

    # ── Server ─────────────────────────────────────────────────────────────────
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)
    workers: int = Field(default=1, description="Uvicorn worker count (use 1 in dev)")

    # ── Database ───────────────────────────────────────────────────────────────
    database_url: PostgresDsn = Field(
        default="postgresql+asyncpg://aegis:aegis@localhost:5432/aegis",
        description="Async PostgreSQL DSN",
    )
    db_pool_size: int = Field(default=10)
    db_max_overflow: int = Field(default=20)
    db_echo: bool = Field(default=False, description="Log all SQL statements (dev only)")

    # ── CORS ───────────────────────────────────────────────────────────────────
    cors_origins: list[str] = Field(
        default=["http://localhost:5173", "http://localhost:3000"],
        description="Allowed CORS origins",
    )

    # ── Logging ────────────────────────────────────────────────────────────────
    log_level: str = Field(default="INFO", description="DEBUG | INFO | WARNING | ERROR")
    log_json: bool = Field(default=False, description="Emit JSON logs (enable in staging/prod)")

    # ── Security ───────────────────────────────────────────────────────────────
    secret_key: str = Field(
        default="change-me-in-production",
        description="Used for JWT signing and other crypto needs",
    )

    # ── Telemetry collection intervals (seconds) ───────────────────────────────
    telemetry_interval_seconds: int = Field(default=5, description="How often psutil polls")

    @model_validator(mode="after")
    def validate_environment(self) -> "Settings":
        if self.environment == "production" and self.secret_key == "change-me-in-production":
            raise ValueError("secret_key must be changed before running in production")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached singleton Settings instance."""
    return Settings()
