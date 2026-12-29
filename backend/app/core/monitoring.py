"""Prometheus metrics definitions and helpers (Grafana Cloud compatible)."""

from __future__ import annotations

import hashlib
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

from prometheus_client import Counter, Gauge, Histogram

HTTP_REQUESTS = Counter(
    "jansaarthi_http_requests_total",
    "Total HTTP requests handled by the backend",
    ["method", "route", "status"],
)
HTTP_REQUEST_DURATION = Histogram(
    "jansaarthi_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "route"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)
HTTP_ERRORS = Counter(
    "jansaarthi_http_errors_total",
    "Total HTTP 4xx/5xx responses",
    ["method", "route", "status"],
)
DOCUMENT_PROCESSING_DURATION = Histogram(
    "jansaarthi_document_processing_duration_seconds",
    "Document upload + AI processing duration",
    ["operation"],
    buckets=(0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0),
)
OCR_FAILURES = Counter(
    "jansaarthi_ocr_failures_total",
    "Document OCR / processing failures",
    ["reason"],
)
UPLOAD_FAILURES = Counter(
    "jansaarthi_upload_failures_total",
    "Document upload and storage failures",
    ["reason"],
)
AI_SERVICE_LATENCY = Histogram(
    "jansaarthi_ai_service_request_duration_seconds",
    "Latency of calls to the AI engine",
    ["operation"],
    buckets=(0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 20.0, 30.0),
)
AI_SERVICE_FAILURES = Counter(
    "jansaarthi_ai_service_failures_total",
    "Failures when calling the AI engine",
    ["operation", "reason"],
)
ELIGIBILITY_ASSESSMENTS = Counter(
    "jansaarthi_eligibility_assessments_total",
    "Eligibility assessments performed",
    ["status"],
)
SUPABASE_OPERATION_LATENCY = Histogram(
    "jansaarthi_supabase_operation_duration_seconds",
    "Supabase database operation latency",
    ["operation", "table"],
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)
SUPABASE_ERRORS = Counter(
    "jansaarthi_supabase_errors_total",
    "Supabase database operation errors",
    ["operation", "table"],
)
SERVICE_UP = Gauge(
    "jansaarthi_service_up",
    "Backend service availability (1 = up, 0 = degraded)",
)
DATABASE_UP = Gauge(
    "jansaarthi_database_up",
    "Supabase database availability (1 = connected, 0 = unavailable)",
)
AI_SERVICE_UP = Gauge(
    "jansaarthi_ai_service_up",
    "AI engine last-call availability (1 = healthy, 0 = failed)",
)
ACTIVE_USERS = Gauge(
    "jansaarthi_active_users",
    "Distinct authenticated users active within the last five minutes",
)
REGISTERED_USERS = Gauge(
    "jansaarthi_users_registered",
    "Current registered user profile count in Supabase",
)
USER_REGISTRATIONS_TOTAL = Counter(
    "jansaarthi_user_registrations_total",
    "Successfully completed citizen account registrations",
)
AI_REQUESTS_TOTAL = Counter(
    "jansaarthi_ai_requests_total",
    "Total AI/RAG requests by category, provider, model, and status",
    ["category", "provider", "model", "status"],
)
GEMINI_INPUT_TOKENS = Counter(
    "jansaarthi_gemini_input_tokens_total",
    "Total Gemini input tokens consumed",
    ["model", "category"],
)
GEMINI_OUTPUT_TOKENS = Counter(
    "jansaarthi_gemini_output_tokens_total",
    "Total Gemini output tokens generated",
    ["model", "category"],
)
GEMINI_ESTIMATED_COST_USD = Counter(
    "jansaarthi_gemini_estimated_cost_usd_total",
    "Estimated Gemini API cost in USD using configured per-model pricing",
    ["model", "category"],
)
AI_REQUEST_FAILURES_TOTAL = Counter(
    "jansaarthi_ai_request_failures_total",
    "Total AI provider request failures",
    ["provider", "reason"],
)
OCR_REQUESTS_TOTAL = Counter(
    "jansaarthi_ocr_requests_total",
    "Total OCR requests by language and status",
    ["language", "status"],
)

_ACTIVE_USER_WINDOW_SECONDS = 5 * 60
_ACTIVE_USER_WRITE_INTERVAL_SECONDS = 30
_ACTIVE_USER_LAST_SEEN: dict[str, float] = {}
_ACTIVE_USER_LAST_PERSISTED: dict[str, float] = {}
_ACTIVE_USER_LOCK = threading.Lock()


def mark_active_user(user_id: str) -> None:
    """Track an authenticated user in memory without exporting an identifier."""
    now = time.monotonic()
    user_key = hashlib.sha256(user_id.encode("utf-8")).hexdigest()
    with _ACTIVE_USER_LOCK:
        _ACTIVE_USER_LAST_SEEN[user_key] = now
        cutoff = now - _ACTIVE_USER_WINDOW_SECONDS
        expired = [key for key, seen_at in _ACTIVE_USER_LAST_SEEN.items() if seen_at < cutoff]
        for key in expired:
            _ACTIVE_USER_LAST_SEEN.pop(key, None)
            _ACTIVE_USER_LAST_PERSISTED.pop(key, None)
        ACTIVE_USERS.set(len(_ACTIVE_USER_LAST_SEEN))


def refresh_active_user_count() -> int:
    """Expire inactive users and refresh the privacy-safe active-user gauge."""
    cutoff = time.monotonic() - _ACTIVE_USER_WINDOW_SECONDS
    with _ACTIVE_USER_LOCK:
        expired = [key for key, seen_at in _ACTIVE_USER_LAST_SEEN.items() if seen_at < cutoff]
        for key in expired:
            _ACTIVE_USER_LAST_SEEN.pop(key, None)
        count = len(_ACTIVE_USER_LAST_SEEN)
        ACTIVE_USERS.set(count)
        return count


async def record_authenticated_activity(db: object, user_id: str) -> None:
    """Persist privacy-safe last activity for cross-instance active-user counts.

    The per-process gauge remains a fallback if the additive Supabase table is
    not installed or temporarily unavailable. Only the authenticated UUID and
    a timestamp are stored; neither is exposed as a Prometheus label.
    """
    mark_active_user(user_id)
    user_key = hashlib.sha256(user_id.encode("utf-8")).hexdigest()
    now = time.monotonic()
    with _ACTIVE_USER_LOCK:
        last_persisted = _ACTIVE_USER_LAST_PERSISTED.get(user_key, 0.0)
        if now - last_persisted < _ACTIVE_USER_WRITE_INTERVAL_SECONDS:
            return
        # Throttle concurrent requests from the same process before awaiting I/O.
        _ACTIVE_USER_LAST_PERSISTED[user_key] = now

    try:
        table = db["user_activity"]  # type: ignore[index]
        await table.upsert_one(
            {
                "user_id": user_id,
                "last_seen_at": datetime.now(UTC).isoformat(),
            },
            on_conflict="user_id",
        )
    except Exception:  # noqa: BLE001 - monitoring cannot block application requests
        # Monitoring must never make an otherwise valid application request fail.
        # Keep the throttle timestamp so a missing migration does not turn every
        # authenticated request into a failed Supabase write attempt.
        return


async def refresh_shared_active_user_count(db: object) -> int:
    """Refresh the gauge from shared Supabase activity, falling back locally."""
    cutoff = datetime.now(UTC) - timedelta(seconds=_ACTIVE_USER_WINDOW_SECONDS)
    try:
        count = await db["user_activity"].count_documents(  # type: ignore[index]
            {"last_seen_at": {"$gte": cutoff.isoformat()}}
        )
    except Exception:  # noqa: BLE001 - fall back when shared telemetry is unavailable
        return refresh_active_user_count()
    ACTIVE_USERS.set(count)
    return count


@contextmanager
def observe_duration(histogram: Histogram, **labels: str) -> Iterator[None]:
    start = time.perf_counter()
    try:
        yield
    finally:
        histogram.labels(**labels).observe(max(0.0, time.perf_counter() - start))
