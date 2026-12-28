"""Application configuration (Supabase-backed backend).

All settings can be supplied through environment variables or a local ``.env``
file (see ``.env.example``). Safe development defaults allow local startup and
the mocked test suite to run without credentials, while production refuses to
start without Supabase and Grafana-safe configuration.
"""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Annotated, Literal

from pydantic import AliasChoices, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

DEV_JWT_SECRET = "dev-only-insecure-jwt-secret-change-me-please-0123456789"


def _parse_list(value: object) -> object:
    """Accept JSON arrays or comma separated strings for list settings."""
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return []
        if raw.startswith("["):
            parsed = json.loads(raw)
            if not isinstance(parsed, list):
                raise ValueError("Expected a JSON list")
            return [str(item).strip() for item in parsed if str(item).strip()]
        return [item.strip() for item in raw.split(",") if item.strip()]
    return value


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "backend/.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    app_name: str = "JANSAARTHI-AI Backend"
    app_version: str = "1.0.0"
    app_env: Literal["development", "test", "production"] = "development"
    app_debug: bool = False
    host: str = "0.0.0.0"
    port: int = Field(default=8000, ge=1, le=65535)
    api_v1_prefix: str = "/api/v1"

    # Supabase (single primary database, Auth, and Storage)
    supabase_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices("SUPABASE_URL", "VITE_SUPABASE_URL"),
    )
    supabase_anon_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "SUPABASE_ANON_KEY",
            "SUPABASE_PUBLISHABLE_KEY",
            "VITE_SUPABASE_PUBLISHABLE_KEY",
        ),
    )
    supabase_service_role_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("SUPABASE_SERVICE_ROLE_KEY", "SUPABASE_SECRET_KEY"),
    )
    supabase_jwt_secret: str = DEV_JWT_SECRET
    supabase_storage_bucket: str = "citizen-documents"
    supabase_schema: str = "public"
    supabase_timeout_seconds: float = Field(default=15.0, gt=0, le=120)
    supabase_storage_timeout_seconds: float = Field(default=30.0, gt=0, le=300)
    supabase_db_connection_string: str | None = Field(
        default=None,
        validation_alias=AliasChoices("SUPABASE_DB_CONNECTION_STRING", "DATABASE_URL"),
    )  # optional direct psycopg DSN for transactions
    auto_seed_schemes: bool = True

    # Gemini stays server-side; never expose this key through Vite.
    gemini_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("GEMINI_CHAT_API_KEY", "GEMINI_API_KEY"),
    )
    gemini_document_model: str = "gemini-3.5-flash-lite"

    # Legacy settings kept for local/dev fallback when Supabase credentials are
    # not configured. Supabase Auth is the source of truth whenever configured.
    jwt_secret_key: str = DEV_JWT_SECRET
    jwt_access_token_expire_minutes: int = Field(default=60, ge=1, le=1440)

    # CORS
    cors_allow_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://localhost:5173",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:5173",
        ]
    )
    cors_allow_credentials: bool = True
    cors_allow_methods: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
    )
    cors_allow_headers: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "Authorization",
            "Content-Type",
            "Accept",
            "Accept-Language",
            "X-Request-ID",
        ]
    )

    # Uploads (Supabase Storage; free-plan constraints are configurable)
    max_upload_size_bytes: int = Field(default=10 * 1024 * 1024, ge=1024, le=50 * 1024 * 1024)
    allowed_upload_content_types: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "application/pdf",
            "image/jpeg",
            "image/jpg",
            "image/png",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ]
    )
    signed_url_expiry_seconds: int = Field(default=300, ge=30, le=3600)

    # AI module (owned by 24501A0575) integration
    ai_service_base_url: str = "http://127.0.0.1:8001"
    ai_service_path_prefix: str = "/api/ai"
    ai_service_timeout_seconds: float = Field(default=20.0, gt=0, le=120)
    ai_service_api_key: str | None = None
    ai_service_api_key_header: str = "X-API-Key"
    ai_service_enabled: bool = True
    ai_service_max_retries: int = Field(default=2, ge=0, le=5)
    ai_service_backoff_seconds: float = Field(default=0.25, ge=0.0, le=5.0)

    # Rate limiting (5 auth attempts per 60 seconds across IP + account)
    rate_limit_enabled: bool = True
    auth_rate_limit_requests: int = Field(default=5, ge=1)
    auth_rate_limit_window_seconds: int = Field(default=60, ge=1)
    default_rate_limit_requests: int = Field(default=120, ge=1)
    default_rate_limit_window_seconds: int = Field(default=60, ge=1)

    # Password recovery email codes (not used for login or registration)
    otp_email_provider: Literal["smtp", "resend"] = "smtp"
    email_name: str | None = Field(
        default=None,
        validation_alias=AliasChoices("EMAIL_NAME", "SMTP_USERNAME"),
    )
    email_password: str | None = Field(
        default=None,
        validation_alias=AliasChoices("EMAIL_PASSWORD", "SMTP_PASSWORD"),
    )
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = Field(default=587, ge=1, le=65535)
    email_from: str | None = None
    resend_api_key: str | None = None
    otp_expiry_seconds: int = Field(default=300, ge=60, le=900)
    otp_max_attempts: int = Field(default=5, ge=1, le=10)
    otp_resend_cooldown_seconds: int = Field(default=45, ge=10, le=300)
    otp_hmac_secret: str | None = None
    support_contact_email: str = "support@jansaarthi.in"

    # Admin RBAC (server-side verified; never trust client role)
    admin_emails: Annotated[list[str], NoDecode] = Field(default_factory=list)

    # Configurable Gemini Token Pricing (USD per 1M tokens)
    gemini_pricing_json: str = (
        '{"gemini-flash-lite-latest":{"input_per_1m":0.10,"output_per_1m":0.40},'
        '"gemini-3.1-flash-lite-preview":{"input_per_1m":0.10,"output_per_1m":0.40},'
        '"gemini-3-flash-preview":{"input_per_1m":0.15,"output_per_1m":0.60},'
        '"gemini-2.5-flash-lite":{"input_per_1m":0.10,"output_per_1m":0.40},'
        '"gemini-2.5-flash":{"input_per_1m":0.15,"output_per_1m":0.60},'
        '"gemini-2.5-pro":{"input_per_1m":1.25,"output_per_1m":10.00}}'
    )

    # AI / OCR Microservice
    ocr_service_url: str = "http://127.0.0.1:8002"
    ocr_timeout_seconds: float = Field(default=90.0, gt=0, le=300)

    # Observability / Grafana Cloud
    metrics_enabled: bool = True
    metrics_token: str | None = None
    grafana_cloud_stack_url: str | None = None
    grafana_prom_remote_write_url: str | None = None
    grafana_prom_username: str | None = None
    grafana_cloud_token: str | None = None
    prometheus_remote_write_enabled: bool = False
    prometheus_config_path: str = "monitoring/prometheus.yml"

    @field_validator(
        "cors_allow_origins",
        "cors_allow_methods",
        "cors_allow_headers",
        "allowed_upload_content_types",
        "admin_emails",
        mode="before",
    )
    @classmethod
    def _split_list_settings(cls, value: object) -> object:
        return _parse_list(value)

    @field_validator("supabase_url", "grafana_cloud_stack_url", "grafana_prom_remote_write_url")
    @classmethod
    def _validate_optional_urls(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        cleaned = value.strip().rstrip("/")
        if not cleaned.startswith(("http://", "https://")):
            raise ValueError("URL settings must start with http:// or https://")
        return cleaned

    @field_validator("supabase_storage_bucket", "supabase_schema")
    @classmethod
    def _validate_identifiers(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned or any(ch in cleaned for ch in " /\\.$"):
            raise ValueError("Supabase bucket/schema names must not contain spaces or special path characters")
        return cleaned

    @field_validator("ai_service_base_url")
    @classmethod
    def _validate_ai_url(cls, value: str) -> str:
        cleaned = value.strip().rstrip("/")
        if not cleaned.startswith(("http://", "https://")):
            raise ValueError("AI_SERVICE_BASE_URL must start with http:// or https://")
        return cleaned

    @field_validator("allowed_upload_content_types")
    @classmethod
    def _normalize_content_types(cls, value: list[str]) -> list[str]:
        normalized = [item.strip().lower() for item in value]
        # Browsers sometimes label JPEG files as image/jpg; canonicalize to image/jpeg.
        if "image/jpg" in normalized and "image/jpeg" not in normalized:
            normalized.append("image/jpeg")
        return list(dict.fromkeys(normalized))

    @model_validator(mode="after")
    def _validate_production(self) -> Settings:
        if self.app_env == "production":
            if not self.supabase_url:
                raise ValueError("SUPABASE_URL must be explicitly configured in production")
            if not self.supabase_anon_key or not self.supabase_service_role_key:
                raise ValueError(
                    "SUPABASE_ANON_KEY and SUPABASE_SERVICE_ROLE_KEY must be configured in production"
                )
            if self.supabase_jwt_secret == DEV_JWT_SECRET or len(self.supabase_jwt_secret) < 32:
                raise ValueError("SUPABASE_JWT_SECRET must be a strong secret (>= 32 characters)")
            if self.app_debug:
                raise ValueError("APP_DEBUG must be false in production")
            if "*" in self.cors_allow_origins:
                raise ValueError("Wildcard CORS origins are not allowed in production")
            if not self.metrics_token:
                raise ValueError("METRICS_TOKEN must be set in production to protect /metrics")
        return self

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def supabase_configured(self) -> bool:
        return bool(self.supabase_url and self.supabase_service_role_key)

    @property
    def grafana_remote_write_configured(self) -> bool:
        return bool(
            self.grafana_prom_remote_write_url
            and self.grafana_prom_username
            and self.grafana_cloud_token
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached application settings."""
    return Settings()
