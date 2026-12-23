"""Password hashing and JWT access token helpers."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

import jwt
from jwt import ExpiredSignatureError, InvalidTokenError
from pwdlib import PasswordHash

from app.core.config import Settings
from app.core.exceptions import UnauthorizedError

# Argon2id via pwdlib's recommended configuration.
_password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored hash without raising."""
    try:
        return _password_hasher.verify(password, password_hash)
    except Exception:  # malformed hash / unsupported algorithm
        return False


def create_access_token(
    subject: str,
    settings: Settings,
    *,
    expires_delta: timedelta | None = None,
    extra_claims: dict[str, Any] | None = None,
) -> tuple[str, int]:
    """Create a signed JWT access token.

    Returns a ``(token, expires_in_seconds)`` tuple.
    """
    now = datetime.now(timezone.utc)
    delta = expires_delta or timedelta(minutes=settings.jwt_access_token_expire_minutes)
    payload: dict[str, Any] = {
        "sub": str(subject),
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + delta).timestamp()),
        "jti": uuid4().hex,
    }
    if extra_claims:
        payload.update(extra_claims)
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, int(delta.total_seconds())


def decode_access_token(token: str, settings: Settings) -> dict[str, Any]:
    """Validate and decode a JWT access token."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["exp", "sub", "type"]},
        )
    except ExpiredSignatureError as exc:
        raise UnauthorizedError("Access token has expired", "token_expired") from exc
    except InvalidTokenError as exc:
        raise UnauthorizedError("Invalid access token", "invalid_token") from exc

    if payload.get("type") != "access":
        raise UnauthorizedError("Invalid access token", "invalid_token")
    return payload
