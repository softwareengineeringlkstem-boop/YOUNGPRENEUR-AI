"""Environment configuration using Pydantic settings validation."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


REPOSITORY_ROOT = Path(__file__).resolve().parents[3]


class AppSettings(BaseSettings):
    app_name: str = "YOUNGPRENEUR_AI"
    app_env: str = "development"
    app_version: str = "0.1.0"
    app_debug: bool = False
    secret_key: str = ""
    database_url: str = ""
    redis_url: str = ""
    celery_broker_url: str = ""
    celery_result_backend: str = ""
    cors_origins: str = "http://127.0.0.1:5173,http://localhost:5173"
    rate_limit_enabled: bool = True
    log_level: str = "INFO"
    openai_api_key: str = ""
    openai_model: str = ""
    xai_api_key: str = ""
    xai_model: str = ""
    storage_provider: str = "local"
    storage_endpoint: str = ""
    storage_bucket: str = ""
    sentry_dsn: str = ""
    frontend_url: str = "http://127.0.0.1:5173"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    mail_from: str = ""

    model_config = SettingsConfigDict(
        env_file=REPOSITORY_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @property
    def testing(self) -> bool:
        return self.app_env == "testing"


def load_settings(config_name: str | None = None) -> AppSettings:
    settings = AppSettings()
    if config_name:
        settings.app_env = config_name
        settings.app_debug = config_name == "development"
    if settings.app_env == "development" and not settings.database_url:
        settings.database_url = "sqlite:///youngpreneur-ai-dev.sqlite3"
    return settings
