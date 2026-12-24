"""Authentication and Supabase Auth JWT verification tests."""

from __future__ import annotations

from datetime import timedelta
from uuid import UUID

import pytest

from app.core.config import Settings
from tests.helpers import DEFAULT_PASSWORD, auth_headers, register_user
from tests.supabase_mock import mint_supabase_jwt


async def test_register_returns_token_and_safe_user(client):
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "New.User@Example.com",
            "password": DEFAULT_PASSWORD,
            "full_name": "  New User  ",
            "phone": "+91 9876543210",
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["expires_in"] > 0
    user = body["user"]
    assert user["email"] == "new.user@example.com"
    assert user["full_name"] == "New User"
    assert user["role"] == "citizen"
    assert user["is_active"] is True
    assert "password" not in user
    assert "password_hash" not in user
    # Supabase Auth IDs are canonical UUIDs.
    UUID(user["id"])


async def test_register_duplicate_email_conflict(client):
    await register_user(client, email="dupe@example.com")
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "DUPE@example.com",
            "password": DEFAULT_PASSWORD,
            "full_name": "Another User",
        },
    )
    assert response.status_code == 409
    assert response.json()["error_code"] == "email_already_registered"


@pytest.mark.parametrize(
    "payload_patch",
    [
        {"password": "short1"},
        {"password": "allletters"},
        {"password": "12345678"},
        {"email": "not-an-email"},
        {"full_name": "A"},
        {"phone": "abc"},
    ],
)
async def test_register_invalid_inputs(client, payload_patch):
    payload = {
        "email": "valid@example.com",
        "password": DEFAULT_PASSWORD,
        "full_name": "Valid Name",
    }
    payload.update(payload_patch)
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 422
    assert response.json()["error_code"] == "validation_error"


async def test_register_rejects_unknown_fields(client):
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "extra@example.com",
            "password": DEFAULT_PASSWORD,
            "full_name": "Extra Field",
            "role": "admin",
        },
    )
    assert response.status_code == 422
    assert DEFAULT_PASSWORD not in response.text


async def test_profile_table_never_stores_passwords(client, db):
    await register_user(client, email="hash@example.com", password="MySecretPass123")
    doc = await db["users"].find_one({"email": "hash@example.com"})
    assert doc is not None
    assert "password" not in doc
    assert "password_hash" not in doc


async def test_login_logout_and_case_insensitive_email(client):
    await register_user(client, email="login@example.com")
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "LOGIN@Example.com", "password": DEFAULT_PASSWORD},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["user"]["email"] == "login@example.com"
    headers = auth_headers(body["access_token"])

    me = await client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "login@example.com"

    logged_out = await client.post("/api/v1/auth/logout", headers=headers)
    assert logged_out.status_code == 200
    assert "logged out" in logged_out.json()["message"].lower()

    after_logout = await client.get("/api/v1/auth/me", headers=headers)
    assert after_logout.status_code == 401


async def test_login_invalid_credentials(client):
    await register_user(client, email="login2@example.com")
    wrong = await client.post(
        "/api/v1/auth/login",
        json={"email": "login2@example.com", "password": "WrongPass123"},
    )
    assert wrong.status_code == 401
    assert wrong.json()["error_code"] == "invalid_credentials"

    missing = await client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": DEFAULT_PASSWORD},
    )
    assert missing.status_code == 401
    assert missing.json()["error_code"] == "invalid_credentials"


async def test_me_requires_valid_token(client):
    missing = await client.get("/api/v1/auth/me")
    assert missing.status_code == 401
    assert missing.json()["error_code"] == "not_authenticated"
    assert missing.headers["www-authenticate"] == "Bearer"

    malformed = await client.get(
        "/api/v1/auth/me", headers={"Authorization": "Bearer not.a.jwt"}
    )
    assert malformed.status_code == 401
    assert malformed.json()["error_code"] == "invalid_token"

    wrong_scheme = await client.get(
        "/api/v1/auth/me", headers={"Authorization": "Basic abc"}
    )
    assert wrong_scheme.status_code == 401


async def test_tampered_expired_and_invalid_claims_rejected(client, settings: Settings):
    data = await register_user(client, email="token@example.com")
    token = data["access_token"]
    tampered = token[:-3] + ("abc" if not token.endswith("abc") else "xyz")
    response = await client.get("/api/v1/auth/me", headers=auth_headers(tampered))
    assert response.status_code == 401

    expired_token, _ = mint_supabase_jwt(
        data["user"]["id"], settings, expires_delta=timedelta(seconds=-5)
    )
    expired = await client.get("/api/v1/auth/me", headers=auth_headers(expired_token))
    assert expired.status_code == 401
    assert expired.json()["error_code"] == "token_expired"

    bad_role_token, _ = mint_supabase_jwt(data["user"]["id"], settings, role="anon")
    bad_role = await client.get("/api/v1/auth/me", headers=auth_headers(bad_role_token))
    assert bad_role.status_code == 401
    assert bad_role.json()["error_code"] == "invalid_token"

    bad_iss_token, _ = mint_supabase_jwt(
        data["user"]["id"], settings, issuer="https://evil.example/issuer"
    )
    bad_iss = await client.get("/api/v1/auth/me", headers=auth_headers(bad_iss_token))
    assert bad_iss.status_code == 401
    assert bad_iss.json()["error_code"] == "invalid_token"


async def test_token_signed_with_other_secret_rejected(client, settings: Settings):
    data = await register_user(client, email="othersecret@example.com")
    other_settings = settings.model_copy(update={"supabase_jwt_secret": "x" * 48})
    token, _ = mint_supabase_jwt(data["user"]["id"], other_settings)
    response = await client.get("/api/v1/auth/me", headers=auth_headers(token))
    assert response.status_code == 401
    assert response.json()["error_code"] == "invalid_token"


async def test_deactivated_account_rejected(client, db):
    data = await register_user(client, email="inactive@example.com")
    await db["users"].update_one(
        {"id": data["user"]["id"]}, {"$set": {"is_active": False}}
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "inactive@example.com", "password": DEFAULT_PASSWORD},
    )
    assert login.status_code == 403
    assert login.json()["error_code"] == "account_inactive"

    me = await client.get("/api/v1/auth/me", headers=auth_headers(data["access_token"]))
    assert me.status_code == 401
    assert me.json()["error_code"] == "user_inactive"
