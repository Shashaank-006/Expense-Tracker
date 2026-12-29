import os
from functools import lru_cache
from typing import List
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "FinSight Smart Expense Tracker API"
    environment: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # Database
    database_url: str = "sqlite:///./expense_tracker.db"

    # JWT & Security
    secret_key: str = "dev-only-insecure-secret-key-change-in-production-min-32"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    receipt_token_expire_minutes: int = 15

    # Auth & Token Policies
    email_verification_expire_hours: int = 24
    password_reset_expire_minutes: int = 60
    resend_verification_cooldown_seconds: int = 60
    require_email_verification: bool = True

    # URLs & CORS
    frontend_url: str = "http://localhost:5173"
    backend_url: str = "http://localhost:8000"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Media / Receipts
    media_root: str = "media"
    max_receipt_size_bytes: int = 5 * 1024 * 1024  # 5 MB

    # Email Delivery
    email_provider: str = "console"  # smtp | resend | console
    email_from: str = "no-reply@example.com"
    email_from_name: str = "FinSight Expense Tracker"

    # SMTP
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = True
    smtp_use_ssl: bool = False

    # Resend
    resend_api_key: str = ""

    @property
    def cors_origins_list(self) -> List[str]:
        if not self.cors_origins:
            return []
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        url = value.strip()
        if url.startswith("postgres://"):
            url = "postgresql://" + url[len("postgres://"):]
        if url.startswith("postgresql://"):
            url = "postgresql+psycopg://" + url[len("postgresql://"):]
        return url

    @field_validator("media_root")
    @classmethod
    def normalize_media_root(cls, value: str) -> str:
        if os.environ.get("VERCEL") and value == "media":
            return "/tmp/media"
        return value

    @field_validator("email_provider")
    @classmethod
    def normalize_provider(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in {"smtp", "resend", "console"}:
            raise ValueError("EMAIL_PROVIDER must be one of: smtp, resend, console")
        return normalized


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
