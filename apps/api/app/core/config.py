"""
Application configuration — all values from environment variables.
Never hardcode secrets here.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import AnyHttpUrl, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---- Application ----
    app_env: Literal["development", "staging", "production"] = "development"
    app_secret_key: str
    app_debug: bool = False
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    frontend_url: AnyHttpUrl = AnyHttpUrl("http://localhost:3000")
    allowed_origins: list[str] = ["http://localhost:3000"]

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_origins(cls, v: str | list[str]) -> list[str]:
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    # ---- Database ----
    database_url: str
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "ids_supplyos"
    postgres_user: str = "ids_user"
    postgres_password: str = ""

    # ---- Redis ----
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # ---- JWT / Auth ----
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    cookie_secure: bool = False
    cookie_samesite: Literal["strict", "lax", "none"] = "lax"

    # ---- Storage ----
    storage_backend: Literal["minio", "s3"] = "minio"
    storage_endpoint: str = "http://localhost:9000"
    storage_access_key: str = ""
    storage_secret_key: str = ""
    storage_bucket_documents: str = "ids-documents"
    storage_bucket_products: str = "ids-products"
    storage_bucket_compliance: str = "ids-compliance"
    storage_region: str = "us-east-1"
    storage_use_ssl: bool = False

    # ---- Email ----
    email_backend: Literal["smtp", "mailhog", "sendgrid"] = "smtp"
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_tls: bool = False
    email_from_address: str = "no-reply@ids-supplyos.tn"
    email_from_name: str = "IDS SupplyOS"

    # ---- AI ----
    ai_provider: Literal["openai", "azure_openai", "anthropic", "local"] = "openai"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    openai_embedding_model: str = "text-embedding-3-small"
    ai_max_tokens: int = 4096
    ai_temperature: float = 0.1

    # ---- Rate Limiting ----
    rate_limit_auth_per_minute: int = 10
    rate_limit_ai_per_minute: int = 20
    rate_limit_api_per_minute: int = 300

    # ---- Logging ----
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    log_format: Literal["json", "text"] = "json"

    # ---- Sentry ----
    sentry_dsn: str = ""
    sentry_environment: str = "development"
    sentry_traces_sample_rate: float = 0.1

    # ---- Feature Flags ----
    feature_ai_enabled: bool = True
    feature_managed_inventory: bool = False
    feature_supplier_portal: bool = False
    feature_marketplace: bool = False

    # ---- Derived ----
    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        if self.is_production:
            if not self.cookie_secure:
                raise ValueError("cookie_secure must be True in production")
            if self.app_secret_key in ("CHANGE_ME_32_CHAR_RANDOM_STRING", ""):
                raise ValueError("app_secret_key must be changed in production")
            if self.jwt_secret_key in ("CHANGE_ME_JWT_SECRET_64_CHAR_RANDOM", ""):
                raise ValueError("jwt_secret_key must be changed in production")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached settings singleton. Import and call this everywhere."""
    return Settings()  # type: ignore[call-arg]
