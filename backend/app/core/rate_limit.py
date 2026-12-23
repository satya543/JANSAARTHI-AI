"""Small in-process sliding-window rate limiter.

Suitable for a single backend instance.  For multi-instance deployments the
same interface can be backed by Redis without changing route code.
"""

from __future__ import annotations

import asyncio
import math
import time
from collections import deque

from fastapi import Request

from app.core.config import Settings
from app.core.exceptions import RateLimitError


class RateLimiter:
    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = {}
        self._lock = asyncio.Lock()

    async def check(self, key: str, max_requests: int, window_seconds: int) -> None:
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

            # Opportunistic cleanup to keep memory bounded.
            if len(self._events) > 10_000:
                stale = [k for k, v in self._events.items() if not v or v[-1] <= cutoff]
                for k in stale:
                    self._events.pop(k, None)

    def reset(self) -> None:
        self._events.clear()


def _client_ip(request: Request) -> str:
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def _settings(request: Request) -> Settings:
    return request.app.state.settings


async def _enforce(request: Request, bucket_name: str, max_requests: int, window_seconds: int) -> None:
    settings = _settings(request)
    if not settings.rate_limit_enabled:
        return
    limiter: RateLimiter = request.app.state.rate_limiter
    await limiter.check(f"{bucket_name}:{_client_ip(request)}", max_requests, window_seconds)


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
    )
