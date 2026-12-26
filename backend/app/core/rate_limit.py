"""Production-safe sliding/fixed-window rate limiter.

Supports multi-worker deployments via atomic PostgreSQL RPC
(``public.check_rate_limit``) on Supabase when connected, with an in-process
sliding-window fallback for local unit tests and offline development.

Auth endpoints enforce **5 attempts per 60 seconds** per-IP AND per-account
(email hash) to mitigate rotating-IP brute-force attacks.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import math
import time
from collections import deque
from typing import Any

from app.core.config import Settings
from app.core.exceptions import RateLimitError
from fastapi import Request

logger = logging.getLogger(__name__)


class RateLimiter:
    """Shared rate limiter supporting Supabase RPC + in-memory fallback."""

    def __init__(self, rpc_caller: Any | None = None) -> None:
        self._events: dict[str, deque[float]] = {}
        self._lock = asyncio.Lock()
        self._rpc_caller = rpc_caller

    def set_rpc_caller(self, rpc_caller: Any | None) -> None:
        self._rpc_caller = rpc_caller

    async def check(self, key: str, max_requests: int, window_seconds: int) -> None:
        if self._rpc_caller is not None:
            try:
                result = await self._rpc_caller(
                    "check_rate_limit",
                    {
                        "p_key": key,
                        "p_max_requests": max_requests,
                        "p_window_seconds": window_seconds,
                    },
                )
                row = result[0] if isinstance(result, list) and result else result
                if isinstance(row, dict) and "allowed" in row:
                    if not row["allowed"]:
                        retry_after = max(1, int(row.get("retry_after_seconds") or window_seconds))
                        raise RateLimitError(retry_after)
                    return
            except RateLimitError:
                raise
            except Exception as exc:  # noqa: BLE001 - fall back cleanly if RPC unavailable
                logger.debug("Rate limit RPC fallback (%s)", type(exc).__name__)

        now = time.monotonic()
        async with self._lock:
            bucket = self._events.setdefault(key, deque())
            cutoff = now - window_seconds
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= max_requests:
                retry_after = max(1, math.ceil(bucket[0] + window_seconds - now))
                raise RateLimitError(retry_after)

            bucket.append(now)

            if len(self._events) > 10_000:
                stale = [k for k, v in self._events.items() if not v or v[-1] <= cutoff]
                for k in stale:
                    self._events.pop(k, None)

    def reset(self) -> None:
        self._events.clear()


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
    if forwarded:
        return forwarded
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


async def _extract_email_hash(request: Request) -> str | None:
    """Safely extract and hash the email from JSON auth bodies without logging PII."""
    try:
        body_bytes = await request.body()
        if not body_bytes:
            return None
        payload = json.loads(body_bytes)
        if isinstance(payload, dict):
            raw_email = payload.get("email")
            if isinstance(raw_email, str) and "@" in raw_email:
                normalized = raw_email.strip().lower().encode("utf-8")
                return hashlib.sha256(normalized).hexdigest()[:24]
    except Exception:  # noqa: BLE001
        return None
    return None


def _settings(request: Request) -> Settings:
    return request.app.state.settings


async def _enforce(
    request: Request,
    bucket_name: str,
    max_requests: int,
    window_seconds: int,
    *,
    per_account: bool = False,
) -> None:
    settings = _settings(request)
    if not settings.rate_limit_enabled:
        return
    limiter: RateLimiter = request.app.state.rate_limiter
    ip = _client_ip(request)
    await limiter.check(f"{bucket_name}:ip:{ip}", max_requests, window_seconds)
    if per_account:
        acct_hash = await _extract_email_hash(request)
        if acct_hash:
            await limiter.check(f"{bucket_name}:acct:{acct_hash}", max_requests, window_seconds)


async def default_rate_limit(request: Request) -> None:
    settings = _settings(request)
    await _enforce(
        request,
        "default",
        settings.default_rate_limit_requests,
        settings.default_rate_limit_window_seconds,
    )


async def auth_rate_limit(request: Request) -> None:
    settings = _settings(request)
    await _enforce(
        request,
        "auth",
        settings.auth_rate_limit_requests,
        settings.auth_rate_limit_window_seconds,
        per_account=True,
    )
