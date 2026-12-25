"""Prometheus metric definitions for JANSAARTHI-AI.

Covers:
1. API request count
2. API latency
3. API errors
4. AI processing duration
5. Document processing failures
6. Eligibility assessment count

Supports custom `CollectorRegistry` instances for isolated unit testing.
"""

from __future__ import annotations

import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from prometheus_client import REGISTRY, CollectorRegistry, Counter, Histogram

API_LATENCY_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)
AI_LATENCY_BUCKETS = (0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0)


@dataclass
class JanSaarthiMetrics:
    """Container holding all Prometheus collectors for a given registry."""

    registry: CollectorRegistry
    api_requests_total: Counter
    api_request_duration_seconds: Histogram
    api_errors_total: Counter
    ai_processing_duration_seconds: Histogram
    document_processing_failures_total: Counter
    eligibility_assessments_total: Counter

    def record_api_request(
        self,
        method: str,
        path: str,
        status_code: int,
        duration_seconds: float,
    ) -> None:
        status_str = str(status_code)
        self.api_requests_total.labels(
            method=method.upper(),
            path=path,
            status_code=status_str,
        ).inc()
        self.api_request_duration_seconds.labels(
            method=method.upper(),
            path=path,
        ).observe(max(0.0, duration_seconds))
        if status_code >= 400:
            error_class = "server_error" if status_code >= 500 else "client_error"
            self.api_errors_total.labels(
                method=method.upper(),
                path=path,
                status_code=status_str,
                error_class=error_class,
            ).inc()

    def record_api_error(
        self,
        method: str,
        path: str,
        status_code: int = 500,
        error_class: str = "unhandled_exception",
    ) -> None:
        self.api_errors_total.labels(
            method=method.upper(),
            path=path,
            status_code=str(status_code),
            error_class=error_class,
        ).inc()

    def record_ai_processing(
        self,
        task_type: str,
        model_or_pipeline: str,
        duration_seconds: float,
    ) -> None:
        self.ai_processing_duration_seconds.labels(
            task_type=task_type,
            pipeline=model_or_pipeline,
        ).observe(max(0.0, duration_seconds))

    def record_document_failure(
        self,
        document_type: str,
        reason: str,
    ) -> None:
        self.document_processing_failures_total.labels(
            document_type=document_type,
            reason=reason,
        ).inc()

    def record_eligibility_assessment(
        self,
        scheme_id: str,
        status: str,
    ) -> None:
        self.eligibility_assessments_total.labels(
            scheme_id=scheme_id,
            status=status,
        ).inc()


def create_metrics(registry: CollectorRegistry | None = None) -> JanSaarthiMetrics:
    """Register JANSAARTHI-AI metrics against the supplied or default Prometheus registry."""
    target_registry = registry if registry is not None else REGISTRY

    return JanSaarthiMetrics(
        registry=target_registry,
        api_requests_total=Counter(
            "jansaarthi_api_requests_total",
            "Total number of HTTP API requests processed.",
            labelnames=("method", "path", "status_code"),
            registry=target_registry,
        ),
        api_request_duration_seconds=Histogram(
            "jansaarthi_api_request_duration_seconds",
            "HTTP API request latency in seconds.",
            labelnames=("method", "path"),
            buckets=API_LATENCY_BUCKETS,
            registry=target_registry,
        ),
        api_errors_total=Counter(
            "jansaarthi_api_errors_total",
            "Total number of HTTP API error responses or unhandled exceptions.",
            labelnames=("method", "path", "status_code", "error_class"),
            registry=target_registry,
        ),
        ai_processing_duration_seconds=Histogram(
            "jansaarthi_ai_processing_duration_seconds",
            "Duration of AI extraction, OCR, or summarization tasks in seconds.",
            labelnames=("task_type", "pipeline"),
            buckets=AI_LATENCY_BUCKETS,
            registry=target_registry,
        ),
        document_processing_failures_total=Counter(
            "jansaarthi_document_processing_failures_total",
            "Total number of document ingestion, OCR, or extraction failures.",
            labelnames=("document_type", "reason"),
            registry=target_registry,
        ),
        eligibility_assessments_total=Counter(
            "jansaarthi_eligibility_assessments_total",
            "Total number of deterministic eligibility assessments executed.",
            labelnames=("scheme_id", "status"),
            registry=target_registry,
        ),
    )


@contextmanager
def track_ai_processing(
    task_type: str,
    pipeline: str = "default",
    metrics: JanSaarthiMetrics | None = None,
) -> Iterator[None]:
    """Context manager to time AI processing tasks and record duration to Prometheus."""
    active_metrics = metrics or DEFAULT_METRICS
    start = time.perf_counter()
    try:
        yield
    finally:
        elapsed = time.perf_counter() - start
        active_metrics.record_ai_processing(
            task_type=task_type,
            model_or_pipeline=pipeline,
            duration_seconds=elapsed,
        )


def _build_default_metrics() -> JanSaarthiMetrics:
    """Create process-default metrics, using an isolated registry if names collide."""
    try:
        return create_metrics()
    except ValueError:
        return create_metrics(registry=CollectorRegistry())


DEFAULT_METRICS = _build_default_metrics()
