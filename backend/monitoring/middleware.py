"""FastAPI/Starlette middleware and scrape endpoint for Prometheus metrics."""

from __future__ import annotations

import time
from collections.abc import Awaitable, Callable

from fastapi import APIRouter, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response as StarletteResponse

from backend.monitoring.metrics import DEFAULT_METRICS, JanSaarthiMetrics


def _resolve_route_template(request: Request) -> str:
    """Use route path template instead of raw URL to prevent label cardinality explosion."""
    route = request.scope.get("route")
    if route is not None and hasattr(route, "path"):
        return str(route.path)
    return request.url.path


class PrometheusMiddleware(BaseHTTPMiddleware):
    """Record API request count, latency, and error counts for every HTTP request."""

    def __init__(
        self,
        app: Callable,
        metrics: JanSaarthiMetrics | None = None,
        exclude_paths: frozenset[str] = frozenset({"/metrics", "/health"}),
    ) -> None:
        super().__init__(app)
        self._metrics = metrics or DEFAULT_METRICS
        self._exclude_paths = exclude_paths

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[StarletteResponse]],
    ) -> StarletteResponse:
        path_preview = request.url.path
        if path_preview in self._exclude_paths:
            return await call_next(request)

        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            elapsed = time.perf_counter() - start
            route_path = _resolve_route_template(request)
            self._metrics.record_api_request(
                method=request.method,
                path=route_path,
                status_code=500,
                duration_seconds=elapsed,
            )
            raise

        elapsed = time.perf_counter() - start
        route_path = _resolve_route_template(request)
        if route_path not in self._exclude_paths:
            self._metrics.record_api_request(
                method=request.method,
                path=route_path,
                status_code=response.status_code,
                duration_seconds=elapsed,
            )
        return response


def create_metrics_endpoint(metrics: JanSaarthiMetrics | None = None) -> APIRouter:
    """Return a FastAPI router serving `/metrics` in Prometheus exposition format."""
    active_metrics = metrics or DEFAULT_METRICS
    router = APIRouter(tags=["monitoring"])

    @router.get("/metrics", include_in_schema=False)
    async def prometheus_metrics() -> Response:
        payload = generate_latest(active_metrics.registry)
        return Response(content=payload, media_type=CONTENT_TYPE_LATEST)

    return router
