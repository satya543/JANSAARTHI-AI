"""Application configuration.

All settings can be supplied through environment variables or a local ``.env``
file (see ``.env.example``).  Safe development defaults are provided so the
application can start without a ``.env`` file, but production mode refuses to
start with default secrets or a default MongoDB connection string.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

DEV_JWT_SECRET = "dev-only-insecure-jwt-secret-change-me-please-0123456789"
DEV_MONGODB_URI = "mongodb://127.0.0.1:27017"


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
        env_file=".env",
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

    # MongoDB
    mongodb_uri: str = DEV_MONGODB_URI
    mongodb_db_name: str = "jansaarthi"
    mongodb_connect_timeout_ms: int = Field(default=3000, ge=100)
    mongodb_server_selection_timeout_ms: int = Field(default=3000, ge=100)
    auto_seed_schemes: bool = True

    # Authentication / JWT
    jwt_secret_key: str = DEV_JWT_SECRET
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    jwt_access_token_expire_minutes: int = Field(default=60, ge=1, le=1440)

    # CORS
    cors_allow_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://localhost:5173"]
    )
    cors_allow_credentials: bool = True
    cors_allow_methods: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
    )
    cors_allow_headers: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["Authorization", "Content-Type", "Accept", "Accept-Language"]
    )

    # Uploads
    max_upload_size_bytes: int = Field(default=10 * 1024 * 1024, ge=1024)
    allowed_upload_content_types: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "application/pdf",
            "image/jpeg",
            "image/png",
            "image/webp",
        ]
    )
    upload_dir: Path = Path("uploads")

    # AI module (owned by 24501A0575) integration
    ai_service_base_url: str = "http://127.0.0.1:8001"
    ai_service_path_prefix: str = "/api/v1"
    ai_service_timeout_seconds: float = Field(default=15.0, gt=0, le=120)
    ai_service_api_key: str | None = None
    ai_service_enabled: bool = True

    # Rate limiting
    rate_limit_enabled: bool = True
    auth_rate_limit_requests: int = Field(default=20, ge=1)
    auth_rate_limit_window_seconds: int = Field(default=60, ge=1)
    default_rate_limit_requests: int = Field(default=120, ge=1)
    default_rate_limit_window_seconds: int = Field(default=60, ge=1)

    @field_validator(
        "cors_allow_origins",
        "cors_allow_methods",
        "cors_allow_headers",
        "allowed_upload_content_types",
        mode="before",
    )
    @classmethod
    def _split_list_settings(cls, value: object) -> object:
        return _parse_list(value)

    @field_validator("mongodb_db_name")
    @classmethod
    def _validate_db_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned or any(ch in cleaned for ch in " /\\.$"):
            raise ValueError("MONGODB_DB_NAME must be a non-empty database name without spaces or special characters")
        return cleaned

    @field_validator("ai_service_base_url")
    @classmethod
    def _validate_ai_url(cls, value: str) -> str:
        cleaned = value.strip().rstrip("/")
        if not cleaned.startswith(("http://", "https://")):
            raise ValueError("AI_SERVICE_BASE_URL must start with http:// or https://")
        return cleaned

    @model_validator(mode="after")
    def _validate_production(self) -> "Settings":
        if self.app_env == "production":
            if self.jwt_secret_key == DEV_JWT_SECRET or len(self.jwt_secret_key) < 32:
                raise ValueError(
                    "JWT_SECRET_KEY must be set to a strong secret (>= 32 characters) in production"
                )
            if not self.mongodb_uri or self.mongodb_uri == DEV_MONGODB_URI:
                raise ValueError("MONGODB_URI must be explicitly configured in production")
            if self.app_debug:
                raise ValueError("APP_DEBUG must be false in production")
            if "*" in self.cors_allow_origins:
                raise ValueError("Wildcard CORS origins are not allowed in production")
        return self

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached application settings."""
    return Settings()
