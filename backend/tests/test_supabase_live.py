"""Opt-in live Supabase smoke tests.

Skipped automatically unless ``RUN_LIVE_SUPABASE_TESTS=1`` is set and valid
Supabase credentials are present in the environment or ``backend/.env``.
Mocked tests are never reported as real Supabase integration tests.
"""

from __future__ import annotations

import os

import httpx
import pytest

from app.core.config import Settings

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_LIVE_SUPABASE_TESTS") != "1",
    reason="Set RUN_LIVE_SUPABASE_TESTS=1 to run live Supabase smoke tests",
)


async def test_live_supabase_postgrest_reachable():
    settings = Settings()
    assert settings.supabase_configured, "SUPABASE_URL and service/secret key required"
    url = f"{settings.supabase_url}/rest/v1/"
    headers = {
        "apikey": settings.supabase_service_role_key or "",
        "Authorization": f"Bearer {settings.supabase_service_role_key or ''}",
    }
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(url, headers=headers)
    assert response.status_code == 200
