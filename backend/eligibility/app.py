"""Standalone FastAPI application factory for local dev, testing, and CI integration checks."""

from __future__ import annotations

from collections.abc import Callable

from fastapi import FastAPI

from backend.eligibility.models import SchemeDefinition
from backend.eligibility.router import (
    AuthenticatedUser,
    create_eligibility_router,
    default_auth_dependency,
)
from backend.monitoring.metrics import DEFAULT_METRICS, JanSaarthiMetrics
from backend.monitoring.middleware import PrometheusMiddleware, create_metrics_endpoint


def create_eligibility_app(
    auth_dependency: Callable[..., AuthenticatedUser] = default_auth_dependency,
    scheme_provider: Callable[[], dict[str, SchemeDefinition]] | None = None,
    metrics: JanSaarthiMetrics | None = None,
) -> FastAPI:
    """Create a FastAPI app mounting eligibility endpoints, `/health`, and `/metrics`."""
    active_metrics = metrics or DEFAULT_METRICS
    app = FastAPI(
        title="JANSAARTHI-AI Eligibility & Validation Service",
        version="1.0.0",
        description=(
            "Deterministic rule-based eligibility evaluation, scheme comparison, "
            "document checklists, application readiness, and form validation API."
        ),
    )
    app.add_middleware(PrometheusMiddleware, metrics=active_metrics)

    @app.get("/health", tags=["system"])
    async def health() -> dict[str, str]:
        return {"status": "ok", "service": "jansaarthi-eligibility"}

    app.include_router(create_metrics_endpoint(metrics=active_metrics))
    app.include_router(
        create_eligibility_router(
            auth_dependency=auth_dependency,
            scheme_provider=scheme_provider,
            metrics=active_metrics,
        )
    )
    return app
