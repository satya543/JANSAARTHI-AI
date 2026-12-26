"""Dedicated Admin authentication and secure observability/monitoring APIs."""

from __future__ import annotations

import logging
import os
import shutil
from typing import Any

import httpx
from app.core.deps import AdminUser, AuthAdapterDep, DbDep, SettingsDep
from app.core.exceptions import ForbiddenError, NotFoundError
from app.core.rate_limit import auth_rate_limit
from app.middleware.observability import RECENT_REQUESTS
from app.models.enums import UserRole
from app.repositories.base import BaseRepository
from app.repositories.users import UserRepository
from app.schemas.auth import LoginRequest, TokenResponse
from app.services.ai_usage_service import AIUsageService
from app.utils.serialization import public_user
from app.utils.time import utcnow
from fastapi import APIRouter, Depends, Query, Request
from prometheus_client import REGISTRY

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["Admin & Monitoring"])


def _collect_prometheus_snapshot() -> dict[str, Any]:
    """Read live counters/histograms from the in-process Prometheus registry."""
    total_requests = 0.0
    total_errors = 0.0
    duration_sum = 0.0
    duration_count = 0.0
    ai_requests = 0.0
    gemini_in = 0.0
    gemini_out = 0.0
    endpoints: dict[str, dict[str, Any]] = {}

    for family in REGISTRY.collect():
        if family.name == "jansaarthi_http_requests":
            for s in family.samples:
                if s.name == "jansaarthi_http_requests_total":
                    val = float(s.value)
                    total_requests += val
                    ep = f"{s.labels.get('method', '')} {s.labels.get('route', '')}".strip()
                    row = endpoints.setdefault(ep, {"endpoint": ep, "requests": 0, "errors": 0})
                    row["requests"] += int(val)
                    if str(s.labels.get("status", "")).startswith(("4", "5")):
                        row["errors"] += int(val)
        elif family.name == "jansaarthi_http_errors":
            for s in family.samples:
                if s.name == "jansaarthi_http_errors_total":
                    total_errors += float(s.value)
        elif family.name == "jansaarthi_http_request_duration_seconds":
            for s in family.samples:
                if s.name.endswith("_sum"):
                    duration_sum += float(s.value)
                elif s.name.endswith("_count"):
                    duration_count += float(s.value)
        elif family.name == "jansaarthi_ai_requests":
            for s in family.samples:
                if s.name == "jansaarthi_ai_requests_total":
                    ai_requests += float(s.value)
        elif family.name == "jansaarthi_gemini_input_tokens":
            for s in family.samples:
                if s.name == "jansaarthi_gemini_input_tokens_total":
                    gemini_in += float(s.value)
        elif family.name == "jansaarthi_gemini_output_tokens":
            for s in family.samples:
                if s.name == "jansaarthi_gemini_output_tokens_total":
                    gemini_out += float(s.value)

    avg_latency_ms = round((duration_sum / duration_count) * 1000, 2) if duration_count > 0 else 0.0
    latencies = sorted(float(r.get("latency_ms", 0)) for r in RECENT_REQUESTS)
    p95 = latencies[int(0.95 * (len(latencies) - 1))] if latencies else 0.0
    p99 = latencies[int(0.99 * (len(latencies) - 1))] if latencies else 0.0

    return {
        "total_requests": int(total_requests),
        "successful_requests": int(max(0.0, total_requests - total_errors)),
        "failed_requests": int(total_errors),
        "avg_response_time_ms": avg_latency_ms,
        "p95_response_time_ms": round(p95, 2),
        "p99_response_time_ms": round(p99, 2),
        "ai_requests": int(ai_requests),
        "gemini_input_tokens": int(gemini_in),
        "gemini_output_tokens": int(gemini_out),
        "endpoints": sorted(endpoints.values(), key=lambda x: x["requests"], reverse=True)[:25],
    }


async def _log_admin_audit(db: Any, admin_id: str, action: str, target: str | None, ip: str | None) -> None:
    try:
        await BaseRepository(db).db["admin_audit_logs"].insert_one(
            {
                "admin_user_id": admin_id,
                "action": action,
                "target_resource": target,
                "ip_address": ip,
                "details": {},
                "created_at": utcnow().isoformat(),
            }
        )
    except Exception as exc:  # noqa: BLE001
        logger.debug("Admin audit log skipped (%s)", type(exc).__name__)


@router.post(
    "/auth/login",
    response_model=TokenResponse,
    summary="Authenticate administrator using Supabase Auth and server-side RBAC",
    dependencies=[Depends(auth_rate_limit)],
)
async def admin_login(
    request: Request,
    payload: LoginRequest,
    db: DbDep,
    settings: SettingsDep,
    auth_adapter: AuthAdapterDep,
) -> dict:
    email = str(payload.email).strip().lower()
    result = await auth_adapter.sign_in(email, payload.password)
    profile = await UserRepository(db).find_by_id(result.user_id)
    is_admin = bool(
        (profile and profile.get("role") == UserRole.admin.value)
        or email in {e.strip().lower() for e in settings.admin_emails}
    )
    if not is_admin:
        raise ForbiddenError(
            "Administrator privileges are required to access the admin console",
            "admin_role_required",
        )
    if profile and profile.get("role") != UserRole.admin.value:
        await UserRepository(db).update(result.user_id, {"role": UserRole.admin.value})
        profile["role"] = UserRole.admin.value
    elif profile is None:
        profile = {
            "id": result.user_id,
            "email": email,
            "full_name": result.user_metadata.get("full_name", "Administrator"),
            "role": UserRole.admin.value,
            "is_active": True,
        }
    ip = request.client.host if request.client else None
    await _log_admin_audit(db, result.user_id, "admin_login", "admin_console", ip)
    return {
        "access_token": result.access_token,
        "token_type": "bearer",
        "expires_in": result.expires_in,
        "user": public_user(profile),
    }


@router.get("/monitoring/overview", summary="Admin monitoring overview KPIs")
async def monitoring_overview(
    admin: AdminUser,
    db: DbDep,
    settings: SettingsDep,
    window: str = Query(default="24h", pattern="^(15m|1h|24h|7d|30d|custom)$"),
) -> dict:
    snap = _collect_prometheus_snapshot()
    usage_rows = await BaseRepository(db).db["ai_usage_logs"].find({}).to_list(length=200)
    db_tokens = sum(int(r.get("total_tokens") or 0) for r in usage_rows)
    total_tokens = max(db_tokens, snap["gemini_input_tokens"] + snap["gemini_output_tokens"])
    return {
        "window": window,
        "last_updated": utcnow().isoformat(),
        "data_source_status": "live",
        **snap,
        "total_tokens_consumed": total_tokens,
        "grafana_remote_write_configured": settings.grafana_remote_write_configured,
    }


@router.get("/monitoring/metrics", summary="Endpoint-level API metrics")
async def monitoring_metrics(admin: AdminUser) -> dict:
    snap = _collect_prometheus_snapshot()
    return {
        "last_updated": utcnow().isoformat(),
        "endpoints": snap["endpoints"],
        "summary": {
            "total_requests": snap["total_requests"],
            "failed_requests": snap["failed_requests"],
            "avg_response_time_ms": snap["avg_response_time_ms"],
        },
    }


@router.get("/monitoring/requests", summary="Sanitized searchable request log")
async def monitoring_requests(
    admin: AdminUser,
    endpoint: str | None = Query(default=None),
    status_code: int | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
) -> dict:
    items = list(RECENT_REQUESTS)[::-1]
    if endpoint:
        items = [r for r in items if endpoint.lower() in str(r.get("endpoint", "")).lower()]
    if status_code is not None:
        items = [r for r in items if r.get("status_code") == status_code]
    return {"items": items[:limit], "total": len(items), "redacted": True}


@router.get("/monitoring/tokens", summary="Gemini token consumption analytics")
async def monitoring_tokens(
    admin: AdminUser,
    db: DbDep,
    settings: SettingsDep,
) -> dict:
    rows = await BaseRepository(db).db["ai_usage_logs"].find({}).to_list(length=500)
    by_model: dict[str, dict[str, Any]] = {}
    by_endpoint: dict[str, int] = {}
    actual_tokens = 0
    estimated_tokens = 0
    for r in rows:
        m = str(r.get("model") or "unknown")
        ep = str(r.get("endpoint") or "unknown")
        inp = int(r.get("input_tokens") or 0)
        out = int(r.get("output_tokens") or 0)
        tot = inp + out
        if r.get("is_estimated"):
            estimated_tokens += tot
        else:
            actual_tokens += tot
        bucket = by_model.setdefault(m, {"model": m, "input_tokens": 0, "output_tokens": 0, "total_tokens": 0})
        bucket["input_tokens"] += inp
        bucket["output_tokens"] += out
        bucket["total_tokens"] += tot
        by_endpoint[ep] = by_endpoint.get(ep, 0) + tot

    return {
        "actual_provider_tokens": actual_tokens,
        "estimated_tokens": estimated_tokens,
        "by_model": list(by_model.values()),
        "by_endpoint": [{"endpoint": k, "total_tokens": v} for k, v in by_endpoint.items()],
        "last_updated": utcnow().isoformat(),
    }


@router.get("/monitoring/costs", summary="Configurable Gemini cost analytics")
async def monitoring_costs(admin: AdminUser, db: DbDep, settings: SettingsDep) -> dict:
    usage_svc = AIUsageService(db, settings)
    pricing = usage_svc.get_pricing_table()
    rows = await BaseRepository(db).db["ai_usage_logs"].find({}).to_list(length=500)
    total_cost = 0.0
    unknown_cost_events = 0
    for r in rows:
        c = r.get("estimated_cost_usd")
        if c is None:
            unknown_cost_events += 1
        else:
            total_cost += float(c)
    return {
        "estimated_total_usd": round(total_cost, 6),
        "unknown_cost_events": unknown_cost_events,
        "pricing_version": "configured_v1",
        "pricing_table": pricing,
        "last_updated": utcnow().isoformat(),
    }


@router.get("/monitoring/services", summary="Infrastructure & external service health")
async def monitoring_services(admin: AdminUser, request: Request, settings: SettingsDep) -> dict:
    disk = shutil.disk_usage(".")
    disk_used_pct = round((disk.used / disk.total) * 100, 1) if disk.total else None

    ocr_status = "unknown"
    ocr_url = os.getenv("OCR_SERVICE_URL", "http://127.0.0.1:8002").rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            r = await client.get(f"{ocr_url}/health")
            ocr_status = "healthy" if r.status_code == 200 else f"degraded ({r.status_code})"
    except Exception:  # noqa: BLE001
        ocr_status = "unreachable"

    db_connected = getattr(request.app.state.db_manager, "connected", False)
    return {
        "services": [
            {"name": "FastAPI Backend", "status": "healthy"},
            {"name": "Supabase PostgreSQL", "status": "healthy" if db_connected else "mock_or_disconnected"},
            {"name": "OCR Microservice", "status": ocr_status},
            {"name": "AI/RAG Engine", "status": "configured" if settings.ai_service_enabled else "disabled"},
            {"name": "Grafana Cloud Remote-Write", "status": "configured" if settings.grafana_remote_write_configured else "not_configured"},
        ],
        "host_metrics": {
            "disk_used_percent": disk_used_pct,
            "cpu_percent": None,  # Not directly measurable without psutil
            "memory_percent": None,
        },
        "last_updated": utcnow().isoformat(),
    }


@router.get("/monitoring/alerts", summary="List monitoring alerts")
async def monitoring_alerts(
    admin: AdminUser,
    db: DbDep,
    status_filter: str | None = Query(default=None, alias="status"),
) -> dict:
    query = {"status": status_filter} if status_filter else {}
    rows = await BaseRepository(db).db["monitoring_alerts"].find(query).to_list(length=100)
    return {"items": rows, "total": len(rows)}


@router.post("/monitoring/alerts/{alert_id}/acknowledge", summary="Acknowledge a monitoring alert")
async def acknowledge_alert(
    alert_id: str,
    request: Request,
    admin: AdminUser,
    db: DbDep,
) -> dict:
    col = BaseRepository(db).db["monitoring_alerts"]
    existing = await col.find_one({"id": alert_id})
    if not existing:
        raise NotFoundError("Alert not found", "alert_not_found")
    await col.update_one(
        {"id": alert_id},
        {"$set": {"status": "acknowledged", "acknowledged_by": admin["id"], "updated_at": utcnow().isoformat()}},
    )
    ip = request.client.host if request.client else None
    await _log_admin_audit(db, admin["id"], "acknowledge_alert", alert_id, ip)
    return {"id": alert_id, "status": "acknowledged"}


@router.post("/monitoring/alerts/{alert_id}/resolve", summary="Resolve a monitoring alert")
async def resolve_alert(
    alert_id: str,
    request: Request,
    admin: AdminUser,
    db: DbDep,
) -> dict:
    col = BaseRepository(db).db["monitoring_alerts"]
    existing = await col.find_one({"id": alert_id})
    if not existing:
        raise NotFoundError("Alert not found", "alert_not_found")
    await col.update_one(
        {"id": alert_id},
        {"$set": {"status": "resolved", "resolved_by": admin["id"], "updated_at": utcnow().isoformat()}},
    )
    ip = request.client.host if request.client else None
    await _log_admin_audit(db, admin["id"], "resolve_alert", alert_id, ip)
    return {"id": alert_id, "status": "resolved"}


@router.get("/monitoring/health", summary="Monitoring subsystem health")
async def monitoring_health(admin: AdminUser) -> dict:
    return {"status": "ok", "timestamp": utcnow().isoformat()}
