"""Configuration, CORS, rate limiting, and safe error-handling tests."""

from __future__ import annotations

import httpx
import pytest
from pydantic import ValidationError

from app.core.config import DEV_JWT_SECRET, DEV_MONGODB_URI, Settings
from app.core.database import get_db
from app.core.deps import get_ai_service
from app.main import create_app
from tests.helpers import DEFAULT_PASSWORD, register_user
from tests.fake_ai import FakeAIService


def test_settings_development_defaults():
    settings = Settings(_env_file=None)
    assert settings.app_env == "development"
    assert settings.mongodb_uri == DEV_MONGODB_URI
    assert settings.jwt_secret_key == DEV_JWT_SECRET
    assert "http://localhost:3000" in settings.cors_allow_origins
    assert settings.api_v1_prefix == "/api/v1"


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


def test_settings_reads_environment_variables(monkeypatch):
    monkeypatch.setenv("CORS_ALLOW_ORIGINS", "https://app.example.com,https://admin.example.com")
    monkeypatch.setenv("MONGODB_URI", "mongodb://db.internal:27017")
    monkeypatch.setenv("MONGODB_DB_NAME", "jansaarthi_env")
    monkeypatch.setenv("JWT_SECRET_KEY", "env-secret-key-0123456789abcdef0123456789")
    settings = Settings(_env_file=None)
    assert settings.cors_allow_origins == [
        "https://app.example.com",
        "https://admin.example.com",
    ]
    assert settings.mongodb_uri == "mongodb://db.internal:27017"
    assert settings.mongodb_db_name == "jansaarthi_env"
    assert settings.jwt_secret_key.startswith("env-secret-key")


def test_production_requires_explicit_secrets():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="production")
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            jwt_secret_key="short",
            mongodb_uri="mongodb://db.example:27017",
        )
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            jwt_secret_key="x" * 48,
            mongodb_uri=DEV_MONGODB_URI,
        )
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            jwt_secret_key="x" * 48,
            mongodb_uri="mongodb://db.example:27017",
            cors_allow_origins="*",
        )

    valid = Settings(
        _env_file=None,
        app_env="production",
        jwt_secret_key="x" * 48,
        mongodb_uri="mongodb://db.example:27017",
        cors_allow_origins=["https://app.example.com"],
        ai_service_base_url="https://ai.example.com",
    )
    assert valid.is_production is True


def test_settings_validation_of_special_fields():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="staging")
    with pytest.raises(ValidationError):
        Settings(_env_file=None, mongodb_db_name="bad name")
    with pytest.raises(ValidationError):
        Settings(_env_file=None, ai_service_base_url="ftp://ai.local")
    with pytest.raises(ValidationError):
        Settings(_env_file=None, jwt_algorithm="none")


async def test_cors_headers(client):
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

    async def override_db():
        return db

    application.dependency_overrides[get_db] = override_db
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

    async def override_db():
        return db

    application.dependency_overrides[get_db] = override_db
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
