"""Standalone FastAPI app factory for the JANSAARTHI-AI intelligence service."""

from __future__ import annotations

from fastapi import FastAPI

from backend.monitoring.metrics import DEFAULT_METRICS, JanSaarthiMetrics
from backend.monitoring.middleware import PrometheusMiddleware, create_metrics_endpoint
from jansaarthi_ai.backend_compat import create_backend_compat_router
from jansaarthi_ai.router import create_ai_router
from jansaarthi_ai.service import JanSaarthiAIService


def create_ai_app(
    service: JanSaarthiAIService | None = None,
    metrics: JanSaarthiMetrics | None = None,
) -> FastAPI:
    active_metrics = metrics or DEFAULT_METRICS
    active_service = service or JanSaarthiAIService(metrics=active_metrics)
    app = FastAPI(
        title="JANSAARTHI-AI Intelligence Service",
        version="1.0.0",
        description=(
            "Complete RAG pipeline, Jina Embeddings v3 (1024-dim), Supabase pgvector retrieval, "
            "document intelligence, contradiction detection, form copilot, multilingual EN/HI/TE, "
            "voice assistant, and deterministic eligibility explanation API."
        ),
    )
    app.add_middleware(PrometheusMiddleware, metrics=active_metrics)
    app.include_router(create_metrics_endpoint(metrics=active_metrics))
    app.include_router(create_ai_router(service=active_service))
    app.include_router(create_backend_compat_router(service=active_service))
    return app
