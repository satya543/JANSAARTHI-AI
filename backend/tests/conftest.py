"""Pytest fixtures: isolated settings, in-memory Supabase doubles, and mocked AI."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest
from app.core.config import Settings
from app.core.database import get_db
from app.core.deps import get_ai_service, get_auth_adapter, get_storage
from app.main import create_app
from app.services.seed import seed_schemes
from tests.fake_ai import FakeAIService
from tests.supabase_mock import (
    FakeSupabaseAuthAdapter,
    FakeSupabaseDatabase,
    FakeSupabaseStorage,
)

TEST_JWT_SECRET = "test-only-supabase-jwt-secret-key-0123456789abcdef"


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        app_env="test",
        app_debug=False,
        supabase_url="https://test-project.supabase.co",
        supabase_anon_key="test-anon-key",
        supabase_service_role_key="test-service-role-key",
        supabase_jwt_secret=TEST_JWT_SECRET,
        supabase_storage_bucket="citizen-documents",
        max_upload_size_bytes=1_000_000,
        allowed_upload_content_types=[
            "application/pdf",
            "image/jpeg",
            "image/jpg",
            "image/png",
        ],
        ai_service_base_url="http://ai.test",
        ai_service_path_prefix="/api/v1",
        ai_service_timeout_seconds=0.5,
        ai_service_api_key="test-ai-key",
        ai_service_enabled=True,
        ai_service_max_retries=0,
        ai_service_backoff_seconds=0.0,
        rate_limit_enabled=False,
        auto_seed_schemes=False,
        metrics_enabled=True,
        metrics_token=None,
    )


@pytest.fixture
def db() -> FakeSupabaseDatabase:
    return FakeSupabaseDatabase("jansaarthi_test")


@pytest.fixture
def fake_auth(settings: Settings) -> FakeSupabaseAuthAdapter:
    return FakeSupabaseAuthAdapter(settings)


@pytest.fixture
def fake_storage(settings: Settings) -> FakeSupabaseStorage:
    return FakeSupabaseStorage(settings)


@pytest.fixture
def fake_ai() -> FakeAIService:
    return FakeAIService()


@pytest.fixture
def app(
    settings: Settings,
    db: FakeSupabaseDatabase,
    fake_auth: FakeSupabaseAuthAdapter,
    fake_storage: FakeSupabaseStorage,
    fake_ai: FakeAIService,
) -> Any:
    application = create_app(settings)

    async def override_get_db() -> FakeSupabaseDatabase:
        return db

    application.dependency_overrides[get_db] = override_get_db
    application.dependency_overrides[get_auth_adapter] = lambda: fake_auth
    application.dependency_overrides[get_storage] = lambda: fake_storage
    application.dependency_overrides[get_ai_service] = lambda: fake_ai
    return application


@pytest.fixture
async def client(app: Any) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client


@pytest.fixture
async def seeded_db(db: FakeSupabaseDatabase) -> FakeSupabaseDatabase:
    await seed_schemes(db)
    return db
