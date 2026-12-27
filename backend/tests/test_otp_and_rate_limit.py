"""Tests for 6-digit Email OTP verification and 5/60s authentication rate limiting."""

from __future__ import annotations

import asyncio
from datetime import timedelta

import httpx
import pytest
from app.core.config import Settings
from app.core.exceptions import RateLimitError
from app.core.rate_limit import RateLimiter
from app.services.otp_service import OTPService, ResendEmailSender
from app.utils.time import utcnow
from tests.conftest import TEST_JWT_SECRET
from tests.fake_ai import FakeAIService
from tests.helpers import DEFAULT_PASSWORD
from tests.supabase_mock import (
    FakeSupabaseAuthAdapter,
    FakeSupabaseDatabase,
    FakeSupabaseStorage,
)


def _make_otp_app(
    *,
    rate_limit_enabled: bool = False,
    auth_rate_limit_requests: int = 5,
    auth_rate_limit_window_seconds: int = 60,
):
    from app.core.database import get_db
    from app.core.deps import get_ai_service, get_auth_adapter, get_storage
    from app.main import create_app

    settings = Settings(
        _env_file=None,
        app_env="test",
        supabase_url="https://test-project.supabase.co",
        supabase_anon_key="test-anon-key",
        supabase_service_role_key="test-service-role-key",
        supabase_jwt_secret=TEST_JWT_SECRET,
        rate_limit_enabled=rate_limit_enabled,
        auth_rate_limit_requests=auth_rate_limit_requests,
        auth_rate_limit_window_seconds=auth_rate_limit_window_seconds,
        auto_seed_schemes=False,
        metrics_enabled=False,
        otp_resend_cooldown_seconds=30,
        otp_expiry_seconds=300,
        otp_max_attempts=5,
    )
    db = FakeSupabaseDatabase("jansaarthi_otp_test")
    auth = FakeSupabaseAuthAdapter(settings)
    storage = FakeSupabaseStorage(settings)
    ai = FakeAIService()
    app = create_app(settings)
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_auth_adapter] = lambda: auth
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_ai_service] = lambda: ai
    return app, db, settings


async def test_otp_register_and_login_flow_and_replay_protection(monkeypatch):
    sent_codes: list[str] = []

    async def fake_send(self, to_email: str, otp_code: str, purpose: str, expires_minutes: int) -> None:
        sent_codes.append(otp_code)

    monkeypatch.setattr("app.services.otp_service.SMTPEmailSender.send_otp_email", fake_send)

    app, db, settings = _make_otp_app()
    # Trigger SMTP path with non-secret test config
    settings.email_name = "test@jansaarthi.in"
    settings.email_password = "app-password-placeholder"

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        # 1. Initiate registration
        r1 = await client.post(
            "/api/v1/auth/register/initiate",
            json={
                "email": "citizen.otp@example.com",
                "password": DEFAULT_PASSWORD,
                "full_name": "Citizen OTP",
            },
        )
        assert r1.status_code == 202, r1.text
        assert r1.json()["otp_required"] is True
        assert len(sent_codes) == 1
        otp_code = sent_codes[0]
        assert len(otp_code) == 6 and otp_code.isdigit()
        assert otp_code not in r1.text

        # Ensure DB stores only hash, never plaintext OTP
        stored = await db["auth_otps"].find_one({"email": "citizen.otp@example.com"})
        assert stored is not None
        assert stored["otp_hash"] != otp_code

        # 2. Verify OTP and receive token
        r2 = await client.post(
            "/api/v1/auth/otp/verify",
            json={
                "email": "citizen.otp@example.com",
                "otp_code": otp_code,
                "purpose": "register",
                "password": DEFAULT_PASSWORD,
                "full_name": "Citizen OTP",
            },
        )
        assert r2.status_code == 200, r2.text
        assert r2.json()["verified"] is True
        assert r2.json()["access_token"]

        # 3. Replay same OTP must fail
        r3 = await client.post(
            "/api/v1/auth/otp/verify",
            json={
                "email": "citizen.otp@example.com",
                "otp_code": otp_code,
                "purpose": "register",
            },
        )
        assert r3.status_code == 401

        # 4. Login initiate -> OTP -> verify
        r4 = await client.post(
            "/api/v1/auth/login/initiate",
            json={"email": "citizen.otp@example.com", "password": DEFAULT_PASSWORD},
        )
        assert r4.status_code == 202
        assert "access_token" not in r4.json()
        login_code = sent_codes[-1]

        r5 = await client.post(
            "/api/v1/auth/otp/verify",
            json={
                "email": "citizen.otp@example.com",
                "otp_code": login_code,
                "purpose": "login",
                "password": DEFAULT_PASSWORD,
            },
        )
        assert r5.status_code == 200
        assert r5.json()["access_token"]


async def test_otp_expiry_invalid_attempts_and_resend_invalidation():
    app, db, settings = _make_otp_app()
    svc = OTPService(db, settings)
    await svc.issue_otp(email="exp@example.com", purpose="login")

    # Force expiry
    rec = await db["auth_otps"].find_one({"email": "exp@example.com"})
    await db["auth_otps"].update_one(
        {"id": rec["id"]},
        {"$set": {"expires_at": (utcnow() - timedelta(seconds=10)).isoformat()}},
    )

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        r_exp = await client.post(
            "/api/v1/auth/otp/verify",
            json={"email": "exp@example.com", "otp_code": "123456", "purpose": "login"},
        )
        assert r_exp.status_code == 401
        assert r_exp.json()["error_code"] == "otp_expired"

        # Resend cooldown check
        await client.post("/api/v1/auth/otp/send", json={"email": "cd@example.com", "purpose": "login"})
        r_cd = await client.post("/api/v1/auth/otp/resend", json={"email": "cd@example.com", "purpose": "login"})
        assert r_cd.status_code == 429

        # Forgot password + Reset password without email enumeration
        r_fp1 = await client.post("/api/v1/auth/forgot-password", json={"email": "nonexistent@example.com"})
        r_fp2 = await client.post("/api/v1/auth/forgot-password", json={"email": "cd@example.com"})
        assert r_fp1.status_code == 200
        assert r_fp2.status_code == 200
        assert r_fp1.json()["message"] == r_fp2.json()["message"]


async def test_auth_rate_limiting_5_per_60s_and_multi_ip():
    app, _, _ = _make_otp_app(rate_limit_enabled=True, auth_rate_limit_requests=5, auth_rate_limit_window_seconds=60)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        # Attempts 1..4 & 5 permitted
        for idx in range(5):
            r = await client.post(
                "/api/v1/auth/login",
                json={"email": f"user{idx}@example.com", "password": "wrong"},
                headers={"X-Forwarded-For": "203.0.113.10"},
            )
            assert r.status_code != 429

        # 6th attempt rejected with 429 + Retry-After
        r6 = await client.post(
            "/api/v1/auth/login",
            json={"email": "user5@example.com", "password": "wrong"},
            headers={"X-Forwarded-For": "203.0.113.10"},
        )
        assert r6.status_code == 429
        assert "retry-after" in {k.lower() for k in r6.headers}

        # Different IP can still attempt a different account
        r_other_ip = await client.post(
            "/api/v1/auth/login",
            json={"email": "other@example.com", "password": "wrong"},
            headers={"X-Forwarded-For": "203.0.113.99"},
        )
        assert r_other_ip.status_code != 429

        # Rotating IPs targeting the SAME account are still blocked after 5 attempts
        for idx in range(5):
            r_rot = await client.post(
                "/api/v1/auth/otp/send",
                json={"email": "target@example.com", "purpose": "login"},
                headers={"X-Forwarded-For": f"198.51.100.{idx + 1}"},
            )
            assert r_rot.status_code != 429
        r_rot_6 = await client.post(
            "/api/v1/auth/otp/send",
            json={"email": "target@example.com", "purpose": "login"},
            headers={"X-Forwarded-For": "198.51.100.99"},
        )
        assert r_rot_6.status_code == 429


async def test_rate_limiter_window_expiration_and_shared_rpc_multi_worker():
    # Window expiration test
    limiter = RateLimiter()
    for _ in range(5):
        await limiter.check("auth:ip:1.2.3.4", 5, 1)
    with pytest.raises(RateLimitError):
        await limiter.check("auth:ip:1.2.3.4", 5, 1)
    await asyncio.sleep(1.05)
    await limiter.check("auth:ip:1.2.3.4", 5, 1)

    # Multi-worker shared RPC simulation (2 independent RateLimiter instances sharing 1 DB state)
    shared_counts: dict[str, int] = {}

    async def fake_rpc(fn_name: str, params: dict) -> dict:
        key = params["p_key"]
        shared_counts[key] = shared_counts.get(key, 0) + 1
        allowed = shared_counts[key] <= params["p_max_requests"]
        return {"allowed": allowed, "current_count": shared_counts[key], "retry_after_seconds": 60 if not allowed else 0}

    worker1 = RateLimiter(rpc_caller=fake_rpc)
    worker2 = RateLimiter(rpc_caller=fake_rpc)
    for i in range(5):
        w = worker1 if i % 2 == 0 else worker2
        await w.check("auth:ip:shared", 5, 60)
    with pytest.raises(RateLimitError):
        await worker2.check("auth:ip:shared", 5, 60)


async def test_resend_email_sender_uses_https_api_and_sends_both_bodies(monkeypatch):
    _, _, settings = _make_otp_app()
    settings.resend_api_key = "test-resend-key"
    settings.email_from = "JANSAARTHI-AI <onboarding@resend.dev>"
    captured: dict = {}

    class FakeResponse:
        is_success = True
        status_code = 200

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def post(self, url, *, headers, json):
            captured.update({"url": url, "headers": headers, "json": json})
            return FakeResponse()

    monkeypatch.setattr("app.services.otp_service.httpx.AsyncClient", lambda **_kwargs: FakeClient())
    sender = ResendEmailSender(settings)
    await sender.send_otp_email("citizen@example.com", "123456", "login", 5)

    assert captured["url"] == "https://api.resend.com/emails"
    assert captured["headers"]["Authorization"] == "Bearer test-resend-key"
    assert captured["json"]["to"] == ["citizen@example.com"]
    assert "123456" in captured["json"]["text"]
    assert "123456" in captured["json"]["html"]


async def test_resend_email_sender_fails_fast_without_credentials():
    from app.core.exceptions import AppError

    _, db, settings = _make_otp_app()
    settings.app_env = "production"
    settings.otp_email_provider = "resend"
    service = OTPService(db, settings)
    with pytest.raises(AppError) as service_error:
        await service.issue_otp(email="citizen@example.com", purpose="login")
    assert service_error.value.status_code == 503
    assert service_error.value.error_code == "email_provider_not_configured"

    settings.app_env = "test"
    sender = ResendEmailSender(settings)
    with pytest.raises(AppError) as exc_info:
        await sender.send_otp_email("citizen@example.com", "123456", "login", 5)

    assert exc_info.value.status_code == 503
    assert exc_info.value.error_code == "email_provider_not_configured"
