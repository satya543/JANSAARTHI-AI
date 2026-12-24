"""Prometheus HTTP metrics and baseline security headers middleware."""

from __future__ import annotations

import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.monitoring import (
    HTTP_ERRORS,
    HTTP_REQUEST_DURATION,
    HTTP_REQUESTS,
)


def _route_label(request: Request) -> str:
    route = request.scope.get("route")
    path = getattr(route, "path", None)
    if isinstance(path, str) and path:
        return path
    return "unmatched"


class PrometheusMiddleware(BaseHTTPMiddleware):
    """Record HTTP request counts, latency, and error rates per route template."""

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path == "/metrics":
            return await call_next(request)

        start = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            duration = max(0.0, time.perf_counter() - start)
            route = _route_label(request)
            method = request.method
            status = str(status_code)
            HTTP_REQUESTS.labels(method=method, route=route, status=status).inc()
            HTTP_REQUEST_DURATION.labels(method=method, route=route).observe(duration)
            if status_code >= 400:
                HTTP_ERRORS.labels(method=method, route=route, status=status).inc()


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Apply conservative security headers to every backend response."""

    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if request.url.path.startswith("/api/"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response
