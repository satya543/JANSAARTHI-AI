"""Pytest fixtures: isolated settings, in-memory MongoDB and mocked AI service."""

from __future__ import annotations

from pathlib import Path
from typing import Any, AsyncIterator

import httpx
import pytest

from app.core.config import Settings
from app.core.database import get_db
from app.core.deps import get_ai_service
from app.main import create_app
from app.services.seed import seed_schemes
from tests.fake_ai import FakeAIService
from tests.mongomock_async import AsyncMockDatabase

TEST_JWT_SECRET = "test-only-jwt-secret-key-0123456789abcdef"


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        _env_file=None,
        app_env="test",
        app_debug=False,
        jwt_secret_key=TEST_JWT_SECRET,
        jwt_access_token_expire_minutes=30,
        mongodb_uri="mongodb://127.0.0.1:27017",
        mongodb_db_name="jansaarthi_test",
        upload_dir=tmp_path / "uploads",
        max_upload_size_bytes=1_000_000,
        allowed_upload_content_types=["application/pdf", "image/jpeg", "image/png", "image/webp"],
        ai_service_base_url="http://ai.test",
        ai_service_timeout_seconds=0.5,
        ai_service_api_key="test-ai-key",
        ai_service_enabled=True,
        rate_limit_enabled=False,
        auto_seed_schemes=False,
    )


@pytest.fixture
def db() -> AsyncMockDatabase:
    return AsyncMockDatabase("jansaarthi_test")


@pytest.fixture
def fake_ai() -> FakeAIService:
    return FakeAIService()


@pytest.fixture
def app(settings: Settings, db: AsyncMockDatabase, fake_ai: FakeAIService) -> Any:
    application = create_app(settings)

    async def override_get_db() -> AsyncMockDatabase:
        return db

    application.dependency_overrides[get_db] = override_get_db
    application.dependency_overrides[get_ai_service] = lambda: fake_ai
    return application


@pytest.fixture
async def client(app: Any) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client


@pytest.fixture
async def seeded_db(db: AsyncMockDatabase) -> AsyncMockDatabase:
    await seed_schemes(db)
    return db
