"""Configuration, CORS, rate limiting, PII redaction, and safe error tests."""

from __future__ import annotations

import httpx
import pytest
from pydantic import ValidationError

from app.core.config import DEV_JWT_SECRET, Settings
from app.core.database import get_db
from app.core.deps import get_ai_service, get_auth_adapter, get_storage
from app.core.security import redact_pii
from app.main import create_app
from tests.fake_ai import FakeAIService
from tests.helpers import DEFAULT_PASSWORD, register_user
from tests.supabase_mock import FakeSupabaseAuthAdapter, FakeSupabaseStorage


def test_settings_development_defaults():
    settings = Settings(_env_file=None)
    assert settings.app_env == "development"
    assert settings.supabase_jwt_secret == DEV_JWT_SECRET
    assert "http://localhost:3000" in settings.cors_allow_origins
    assert settings.api_v1_prefix == "/api/v1"
    assert settings.supabase_storage_bucket == "citizen-documents"


def test_settings_env_list_parsing():
    settings = Settings(
        _env_file=None,
        cors_allow_origins="http://a.test, http://b.test",
        allowed_upload_content_types='["application/pdf", "image/png"]',
        cors_allow_methods="GET,POST",
    )
    assert settings.cors_allow_origins == ["http://a.test", "http://b.test"]
    assert settings.allowed_upload_content_types == ["application/pdf", "image/png"]
    assert settings.cors_allow_methods == ["GET", "POST"]


def test_settings_reads_supabase_and_alias_env_vars(monkeypatch):
    monkeypatch.setenv("CORS_ALLOW_ORIGINS", "https://app.example.com,https://admin.example.com")
    monkeypatch.setenv("SUPABASE_URL", "https://proj.supabase.co")
    monkeypatch.setenv("VITE_SUPABASE_PUBLISHABLE_KEY", "sb_publishable_test")
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "sb_secret_test")
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@host:5432/postgres")
    monkeypatch.setenv("SUPABASE_JWT_SECRET", "env-secret-key-0123456789abcdef0123456789")
    settings = Settings(_env_file=None)
    assert settings.cors_allow_origins == [
        "https://app.example.com",
        "https://admin.example.com",
    ]
    assert settings.supabase_url == "https://proj.supabase.co"
    assert settings.supabase_anon_key == "sb_publishable_test"
    assert settings.supabase_service_role_key == "sb_secret_test"
    assert settings.supabase_db_connection_string == "postgresql://user:pass@host:5432/postgres"
    assert settings.supabase_configured is True


def test_production_requires_explicit_secrets():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="production")
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            supabase_url="https://proj.supabase.co",
            supabase_anon_key="anon",
            supabase_service_role_key="service",
            supabase_jwt_secret="short",
        )
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            supabase_url="https://proj.supabase.co",
            supabase_anon_key="anon",
            supabase_service_role_key="service",
            supabase_jwt_secret="x" * 48,
            cors_allow_origins="*",
            metrics_token="metrics-secret",
        )
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            supabase_url="https://proj.supabase.co",
            supabase_anon_key="anon",
            supabase_service_role_key="service",
            supabase_jwt_secret="x" * 48,
            cors_allow_origins=["https://app.example.com"],
            metrics_token=None,
        )

    valid = Settings(
        _env_file=None,
        app_env="production",
        supabase_url="https://proj.supabase.co",
        supabase_anon_key="anon",
        supabase_service_role_key="service",
        supabase_jwt_secret="x" * 48,
        cors_allow_origins=["https://app.example.com"],
        ai_service_base_url="https://ai.example.com",
        metrics_token="metrics-secret-token",
    )
    assert valid.is_production is True


def test_settings_validation_of_special_fields():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="staging")
    with pytest.raises(ValidationError):
        Settings(_env_file=None, supabase_storage_bucket="bad bucket")
    with pytest.raises(ValidationError):
        Settings(_env_file=None, ai_service_base_url="ftp://ai.local")


def test_pii_redaction():
    raw = "Bearer abc.def.ghi aadhaar=1234 5678 9012 pan=ABCDE1234F email=user@example.com phone=+919876543210 token=secret123"
    redacted = redact_pii(raw)
    assert "abc.def.ghi" not in redacted
    assert "1234 5678 9012" not in redacted
    assert "ABCDE1234F" not in redacted
    assert "user@example.com" not in redacted
    assert "9876543210" not in redacted
    assert "secret123" not in redacted


async def test_cors_and_security_headers(client):
    allowed = await client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert allowed.status_code == 200
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:3000"
    assert allowed.headers.get("access-control-allow-credentials") == "true"

    denied = await client.get("/health", headers={"Origin": "http://evil.example"})
    assert denied.status_code == 200
    assert "access-control-allow-origin" not in denied.headers
    assert denied.headers.get("x-content-type-options") == "nosniff"
    assert denied.headers.get("x-frame-options") == "DENY"
    assert denied.headers.get("x-request-id")


async def test_auth_rate_limit_applies(settings, db, fake_ai):
    limited_settings = settings.model_copy(
        update={
            "rate_limit_enabled": True,
            "auth_rate_limit_requests": 2,
            "auth_rate_limit_window_seconds": 60,
            "default_rate_limit_requests": 1000,
        }
    )
    application = create_app(limited_settings)
    application.dependency_overrides[get_db] = lambda: db
    application.dependency_overrides[get_auth_adapter] = lambda: FakeSupabaseAuthAdapter(limited_settings)
    application.dependency_overrides[get_storage] = lambda: FakeSupabaseStorage(limited_settings)
    application.dependency_overrides[get_ai_service] = lambda: fake_ai

    transport = httpx.ASGITransport(app=application)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        first = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "limited@example.com",
                "password": DEFAULT_PASSWORD,
                "full_name": "Limited User",
            },
        )
        assert first.status_code == 201
        second = await client.post(
            "/api/v1/auth/login",
            json={"email": "limited@example.com", "password": "WrongPass123"},
        )
        assert second.status_code == 401
        third = await client.post(
            "/api/v1/auth/login",
            json={"email": "limited@example.com", "password": DEFAULT_PASSWORD},
        )
        assert third.status_code == 429
        assert third.json()["error_code"] == "rate_limit_exceeded"
        assert int(third.headers["retry-after"]) >= 1


async def test_default_rate_limit_applies_to_protected_routes(settings, db, fake_ai):
    limited_settings = settings.model_copy(
        update={
            "rate_limit_enabled": True,
            "auth_rate_limit_requests": 100,
            "default_rate_limit_requests": 2,
            "default_rate_limit_window_seconds": 60,
        }
    )
    application = create_app(limited_settings)
    application.dependency_overrides[get_db] = lambda: db
    application.dependency_overrides[get_auth_adapter] = lambda: FakeSupabaseAuthAdapter(limited_settings)
    application.dependency_overrides[get_storage] = lambda: FakeSupabaseStorage(limited_settings)
    application.dependency_overrides[get_ai_service] = lambda: fake_ai

    transport = httpx.ASGITransport(app=application)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        data = await register_user(client, email="defaultlimit@example.com")
        headers = {"Authorization": f"Bearer {data['access_token']}"}
        assert (await client.get("/api/v1/users/me", headers=headers)).status_code == 200
        assert (await client.get("/api/v1/users/me", headers=headers)).status_code == 200
        blocked = await client.get("/api/v1/users/me", headers=headers)
        assert blocked.status_code == 429
        assert int(blocked.headers["retry-after"]) >= 1


async def test_unhandled_errors_do_not_leak_details(app):
    @app.get("/_boom")
    async def boom():
        raise RuntimeError("super secret internal detail")

    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/_boom")
    assert response.status_code == 500
    assert response.json() == {
        "detail": "An internal server error occurred",
        "error_code": "internal_error",
    }
    assert "super secret" not in response.text
    assert "Traceback" not in response.text


async def test_unknown_route_uses_consistent_error_shape(client):
    response = await client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    body = response.json()
    assert body["error_code"] == "http_404"
    assert "detail" in body
