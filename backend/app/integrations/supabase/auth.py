"""Supabase Auth adapter and secure access-token verification.

Supabase Auth is the single source of truth for identities. Access tokens are
verified locally against the project JWT secret (HS256) or the project JWKS
endpoint (asymmetric algorithms) before any user ID is trusted. Frontend-
supplied user IDs are never used to identify the caller.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import jwt
from app.core.config import Settings
from app.core.exceptions import (
    AppError,
    ConflictError,
    ForbiddenError,
    UnauthorizedError,
)
from jwt import ExpiredSignatureError, InvalidTokenError, PyJWKClient

from supabase import acreate_client

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SupabaseAuthResult:
    access_token: str
    expires_in: int
    user_id: str
    email: str
    user_metadata: dict[str, Any]


class SupabaseAuthAdapter:
    """Wraps Supabase Auth GoTrue and verifies Supabase-issued JWTs."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._jwks_client: PyJWKClient | None = None

    async def _anon_client(self) -> Any:
        if not self.settings.supabase_url or not self.settings.supabase_anon_key:
            raise UnauthorizedError("Supabase Auth is not configured", "auth_not_configured")
        return await acreate_client(
            self.settings.supabase_url,
            self.settings.supabase_anon_key,
        )

    @staticmethod
    async def _close_client(client: Any) -> None:
        if client is None:
            return
        try:
            await client.auth.close()
        except Exception as exc:  # noqa: BLE001
            logger.debug("Ignored Supabase auth client close error: %s", type(exc).__name__)

    async def sign_up(
        self,
        email: str,
        password: str,
        *,
        metadata: dict[str, Any] | None = None,
    ) -> SupabaseAuthResult:
        if not self.settings.supabase_url or not self.settings.supabase_anon_key:
            raise UnauthorizedError("Supabase Auth is not configured", "auth_not_configured")
        client = await self._anon_client()
        try:
            response = await client.auth.sign_up(
                {
                    "email": email,
                    "password": password,
                    "options": {"data": metadata or {}},
                }
            )
        except Exception as exc:
            message = str(exc).lower()
            if "rate limit" in message or "too many" in message:
                logger.warning("Supabase sign_up email rate limited")
                raise UnauthorizedError(
                    "Verification email service is temporarily rate limited. Please use 6-digit OTP verification or try again shortly.",
                    "email_rate_limit",
                ) from exc
            if "already" in message or "registered" in message or "409" in message:
                raise ConflictError(
                    "An account with this email already exists", "email_already_registered"
                ) from exc
            logger.warning("Supabase sign_up failed (%s)", type(exc).__name__)
            raise UnauthorizedError("Registration failed", "auth_error") from exc
        finally:
            await self._close_client(client)
        if not response.user:
            raise ConflictError(
                "An account with this email already exists; please log in",
                "email_already_registered",
            )
        if not response.session:
            raise UnauthorizedError(
                "Account created. Please verify your email address before signing in.",
                "email_not_verified",
            )
        return SupabaseAuthResult(
            access_token=response.session.access_token,
            expires_in=int(response.session.expires_in or 3600),
            user_id=str(response.user.id),
            email=str(response.user.email or email),
            user_metadata=dict(response.user.user_metadata or {}),
        )

    async def sign_in(self, email: str, password: str) -> SupabaseAuthResult:
        if not self.settings.supabase_url or not self.settings.supabase_anon_key:
            raise UnauthorizedError("Supabase Auth is not configured", "auth_not_configured")
        client = await self._anon_client()
        try:
            response = await client.auth.sign_in_with_password(
                {"email": email, "password": password}
            )
        except Exception as exc:
            msg = str(exc).lower()
            logger.warning("Supabase sign_in failed (%s)", type(exc).__name__)
            if "email not confirmed" in msg or "not confirmed" in msg:
                raise UnauthorizedError(
                    "Please verify your email address before signing in.",
                    "email_not_verified",
                ) from exc
            if "rate limit" in msg or "too many" in msg:
                raise UnauthorizedError(
                    "Too many sign-in attempts. Please try again in a minute.",
                    "email_rate_limit",
                ) from exc
            if any(k in msg for k in ("connect", "timeout", "timed out", "network", "502", "503", "504")):
                raise AppError(
                    "Authentication service is temporarily unavailable. Please try again shortly.",
                    error_code="auth_service_unavailable",
                    status_code=503,
                ) from exc
            raise UnauthorizedError("Invalid email or password", "invalid_credentials") from exc
        finally:
            await self._close_client(client)
        if not response.session or not response.user:
            raise UnauthorizedError("Invalid email or password", "invalid_credentials")
        return SupabaseAuthResult(
            access_token=response.session.access_token,
            expires_in=int(response.session.expires_in or 3600),
            user_id=str(response.user.id),
            email=str(response.user.email or email),
            user_metadata=dict(response.user.user_metadata or {}),
        )

    async def sign_out(self, access_token: str) -> None:
        if not self.settings.supabase_url or not self.settings.supabase_anon_key:
            return
        client = None
        try:
            client = await self._anon_client()
            await client.auth.set_session(access_token, "")
            await client.auth.sign_out()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Supabase sign_out failed (%s)", type(exc).__name__)
        finally:
            await self._close_client(client)

    async def get_user(self, access_token: str) -> dict[str, Any]:
        """Fetch authoritative user details from Supabase Auth using the token."""
        self.verify_access_token(access_token)
        if not self.settings.supabase_url or not self.settings.supabase_anon_key:
            raise UnauthorizedError("Supabase Auth is not configured", "auth_not_configured")
        client = await self._anon_client()
        try:
            response = await client.auth.get_user(access_token)
        except Exception as exc:
            raise UnauthorizedError("Invalid or expired access token", "invalid_token") from exc
        finally:
            await self._close_client(client)
        if response is None or response.user is None:
            raise UnauthorizedError("Invalid or expired access token", "invalid_token")
        return {
            "id": str(response.user.id),
            "email": str(response.user.email or ""),
            "user_metadata": dict(response.user.user_metadata or {}),
        }

    def verify_access_token(self, token: str) -> dict[str, Any]:
        """Verify Supabase JWT signature and standard Supabase Auth claims."""
        try:
            header = jwt.get_unverified_header(token)
        except InvalidTokenError as exc:
            raise UnauthorizedError("Invalid access token", "invalid_token") from exc

        algorithm = header.get("alg")
        key: Any
        if algorithm in {"HS256", "HS384", "HS512"}:
            key = self.settings.supabase_jwt_secret
            algorithms = [algorithm]
        elif algorithm in {"ES256", "ES384", "RS256", "RS384", "EdDSA"}:
            if self._jwks_client is None:
                jwks_url = f"{self.settings.supabase_url}/auth/v1/.well-known/jwks.json"
                self._jwks_client = PyJWKClient(jwks_url, cache_keys=True)
            try:
                key = self._jwks_client.get_signing_key_from_jwt(token).key
            except Exception as exc:
                raise UnauthorizedError("Unable to verify access token", "invalid_token") from exc
            algorithms = [algorithm]
        else:
            raise UnauthorizedError("Invalid access token algorithm", "invalid_token")

        try:
            payload = jwt.decode(
                token,
                key,
                algorithms=algorithms,
                audience="authenticated",
                options={"require": ["exp", "sub"]},
            )
        except ExpiredSignatureError as exc:
            raise UnauthorizedError("Access token has expired", "token_expired") from exc
        except InvalidTokenError as exc:
            raise UnauthorizedError("Invalid access token", "invalid_token") from exc

        iss = str(payload.get("iss", "")).rstrip("/")
        if not iss or not iss.endswith("/auth/v1"):
            raise UnauthorizedError("Invalid access token issuer", "invalid_token")
        if self.settings.supabase_url and self.settings.is_production:
            expected_iss = f"{self.settings.supabase_url.rstrip('/')}/auth/v1"
            if iss != expected_iss:
                raise UnauthorizedError("Invalid access token issuer", "invalid_token")
        if payload.get("role") != "authenticated":
            raise UnauthorizedError("Invalid access token role", "invalid_token")
        if not payload.get("sub"):
            raise UnauthorizedError("Invalid access token subject", "invalid_token")
        return payload

    @staticmethod
    def is_token_expired_error(exc: Exception) -> bool:
        return isinstance(exc, UnauthorizedError) and exc.error_code == "token_expired"

    @staticmethod
    def forbidden(message: str) -> ForbiddenError:
        return ForbiddenError(message, "account_inactive")

    async def reset_password(self, email: str, new_password: str) -> None:
        """Update password for a verified user via Supabase Auth Admin API."""
        if not self.settings.supabase_url or not self.settings.supabase_service_role_key:
            raise UnauthorizedError("Supabase Auth is not configured", "auth_not_configured")
        admin_client = await acreate_client(
            self.settings.supabase_url,
            self.settings.supabase_service_role_key,
        )
        try:
            users_resp = await admin_client.auth.admin.list_users()
            target_id: str | None = None
            normalized = email.strip().lower()
            for usr in getattr(users_resp, "users", users_resp) or []:
                if str(getattr(usr, "email", "")).strip().lower() == normalized:
                    target_id = str(usr.id)
                    break
            if target_id:
                await admin_client.auth.admin.update_user_by_id(
                    target_id, {"password": new_password}
                )
        finally:
            await self._close_client(admin_client)

    async def create_and_confirm_user_via_admin(
        self,
        email: str,
        password: str,
        *,
        metadata: dict[str, Any] | None = None,
    ) -> SupabaseAuthResult:
        """Create (or confirm existing unverified) user via Supabase Admin API after OTP verification."""
        if not self.settings.supabase_url or not self.settings.supabase_service_role_key:
            raise UnauthorizedError("Supabase Auth is not configured", "auth_not_configured")
        admin_client = await acreate_client(
            self.settings.supabase_url,
            self.settings.supabase_service_role_key,
        )
        normalized = email.strip().lower()
        try:
            users_resp = await admin_client.auth.admin.list_users()
            existing = None
            for usr in getattr(users_resp, "users", users_resp) or []:
                if str(getattr(usr, "email", "")).strip().lower() == normalized:
                    existing = usr
                    break
            if existing is not None:
                if getattr(existing, "email_confirmed_at", None):
                    raise ConflictError(
                        "An account with this email already exists; please sign in",
                        "email_already_registered",
                    )
                await admin_client.auth.admin.update_user_by_id(
                    str(existing.id),
                    {"password": password, "email_confirm": True, "user_metadata": metadata or {}},
                )
            else:
                await admin_client.auth.admin.create_user(
                    {
                        "email": normalized,
                        "password": password,
                        "email_confirm": True,
                        "user_metadata": metadata or {},
                    }
                )
        finally:
            await self._close_client(admin_client)
        return await self.sign_in(normalized, password)
