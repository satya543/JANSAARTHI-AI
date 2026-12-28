"""Supabase client connection management.

The backend uses the service-role key *only* on the server side for trusted
operations; every repository additionally enforces ``user_id`` ownership and
the database enforces Row Level Security as a second layer.  A separate anon
client is available for RLS-scoped operations when a caller's JWT is supplied.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from app.core.config import Settings
from app.core.monitoring import (
    DATABASE_UP,
    SUPABASE_ERRORS,
    SUPABASE_OPERATION_LATENCY,
    observe_duration,
)
from supabase.lib.client_options import AsyncClientOptions

from supabase import AsyncClient, acreate_client

logger = logging.getLogger(__name__)


class SupabaseManager:
    """Owns process-wide Supabase async clients and health checks."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._service_client: AsyncClient | None = None
        self._anon_client: AsyncClient | None = None
        self.connected: bool = False
        self.last_error: str | None = None

    def _options(self) -> AsyncClientOptions:
        return AsyncClientOptions(
            schema=self.settings.supabase_schema,
            postgrest_client_timeout=self.settings.supabase_timeout_seconds,
            storage_client_timeout=self.settings.supabase_storage_timeout_seconds,
        )

    async def connect(self) -> bool:
        """Initialize clients and verify PostgREST connectivity.

        Startup does not crash when Supabase is temporarily unavailable so that
        health and docs endpoints remain reachable.
        """
        if not self.settings.supabase_configured:
            self.connected = False
            self.last_error = "Supabase credentials are not configured"
            logger.warning(
                "Supabase credentials are not configured; protected endpoints will return 503."
            )
            return False
        try:
            options = self._options()
            if self._service_client is None:
                self._service_client = await acreate_client(
                    self.settings.supabase_url,
                    self.settings.supabase_service_role_key,
                    options=options,
                )
            if self.settings.supabase_anon_key and self._anon_client is None:
                self._anon_client = await acreate_client(
                    self.settings.supabase_url,
                    self.settings.supabase_anon_key,
                    options=options,
                )
            # A minimal read validates URL/key/PostgREST availability without
            # touching any PII tables.
            with observe_duration(SUPABASE_OPERATION_LATENCY, operation="ping", table="schemes"):
                await self._service_client.table("schemes").select("id").limit(1).execute()
            self.connected = True
            self.last_error = None
            DATABASE_UP.set(1)
            logger.info("Connected to Supabase PostgREST")
        except Exception as exc:  # noqa: BLE001 - never log keys or URLs with credentials
            self.connected = False
            self.last_error = type(exc).__name__
            SUPABASE_ERRORS.labels(operation="connect", table="schemes").inc()
            DATABASE_UP.set(0)
            cause = exc.__cause__ or exc.__context__
            status_code = getattr(exc, "status_code", None)
            error_code = getattr(exc, "code", None)
            detail = str(exc)
            for secret in (
                self.settings.supabase_service_role_key,
                self.settings.supabase_anon_key,
                self.settings.supabase_jwt_secret,
                self.settings.supabase_db_connection_string,
            ):
                if secret:
                    detail = detail.replace(secret, "[redacted]")
            detail = re.sub(r"sb_(?:secret|publishable)_[A-Za-z0-9_-]+", "[redacted]", detail)
            detail = re.sub(r"eyJ[A-Za-z0-9._-]{20,}", "[redacted]", detail)
            detail = detail[:240].replace("\n", " ").replace("\r", " ")
            logger.warning(
                "Supabase startup ping failed (type=%s, status=%s, code=%s, cause=%s, detail=%s). "
                "Protected endpoints will return 503 until reachable.",
                type(exc).__name__,
                status_code if isinstance(status_code, (int, str)) else "unknown",
                error_code if isinstance(error_code, (int, str)) else "unknown",
                type(cause).__name__ if cause else "none",
                detail or "no detail",
            )
        return self.connected

    async def ping(self) -> bool:
        if self._service_client is None:
            self.connected = False
            DATABASE_UP.set(0)
            return False
        try:
            with observe_duration(SUPABASE_OPERATION_LATENCY, operation="ping", table="schemes"):
                await self._service_client.table("schemes").select("id").limit(1).execute()
            self.connected = True
            self.last_error = None
            DATABASE_UP.set(1)
            return True
        except Exception as exc:  # noqa: BLE001
            self.connected = False
            self.last_error = type(exc).__name__
            SUPABASE_ERRORS.labels(operation="ping", table="schemes").inc()
            DATABASE_UP.set(0)
            return False

    @property
    def service_client(self) -> AsyncClient:
        if self._service_client is None:
            raise RuntimeError("Supabase service client is not initialized")
        return self._service_client

    @property
    def anon_client(self) -> AsyncClient | None:
        return self._anon_client

    async def user_client(self, access_token: str) -> AsyncClient:
        """Create an RLS-scoped async client acting with the caller's access token."""
        if not self.settings.supabase_url or not self.settings.supabase_anon_key:
            raise RuntimeError("Supabase URL and anon/publishable key are required")
        client = await acreate_client(
            self.settings.supabase_url,
            self.settings.supabase_anon_key,
            options=AsyncClientOptions(
                schema=self.settings.supabase_schema,
                postgrest_client_timeout=self.settings.supabase_timeout_seconds,
            ),
        )
        await client.auth.set_session(access_token, "")  # access token only; no refresh token
        return client

    async def close(self) -> None:
        for attr in ("_service_client", "_anon_client"):
            client: Any = getattr(self, attr)
            if client is not None:
                try:
                    await client.auth.close()
                except Exception as exc:  # noqa: BLE001
                    logger.debug("Ignored Supabase client close error: %s", type(exc).__name__)
                setattr(self, attr, None)
        self.connected = False
        DATABASE_UP.set(0)
