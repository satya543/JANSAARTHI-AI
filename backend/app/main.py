"""FastAPI application factory and entry point (Supabase-backed)."""

from __future__ import annotations

import hmac
import logging
from contextlib import asynccontextmanager

import httpx
from app.api.v1 import api_router
from app.core.config import Settings, get_settings
from app.core.database import DatabaseManager
from app.core.deps import CurrentUser
from app.core.exceptions import AppError, DatabaseUnavailableError
from app.core.monitoring import (
    DATABASE_UP,
    REGISTERED_USERS,
    SERVICE_UP,
    refresh_shared_active_user_count,
)
from app.core.rate_limit import RateLimiter
from app.core.security import redact_pii
from app.integrations.supabase.auth import SupabaseAuthAdapter
from app.integrations.supabase.storage import SupabaseStorage
from app.middleware.correlation import CorrelationIdMiddleware
from app.middleware.observability import PrometheusMiddleware, SecurityHeadersMiddleware
from app.repositories.users import UserRepository
from app.services.ai_client import HybridAIService
from app.services.seed import seed_schemes
from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from starlette.exceptions import HTTPException as StarletteHTTPException


class _PIIRedactingFilter(logging.Filter):
    """Redact citizen identifiers and secrets from log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            rendered = record.getMessage()
            redacted = redact_pii(rendered)
            if redacted != rendered:
                record.msg = redacted
                record.args = ()
        except Exception:  # noqa: BLE001 - never break logging
            return True
        return True


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
for _handler in logging.getLogger().handlers:
    _handler.addFilter(_PIIRedactingFilter())
logger = logging.getLogger(__name__)

API_DESCRIPTION = """
Backend API for JANSAARTHI-AI — a government scheme discovery, eligibility,
document management and application tracking platform powered by Supabase
(PostgreSQL, Auth, private Storage) and the AI/RAG engine.

* All `/api/v1` endpoints except register/login require a Supabase Auth Bearer JWT.
* Uploaded documents are stored in a private Supabase Storage bucket and are
  only accessible to their owning citizen (via backend ownership checks + RLS).
* AI features are delegated to the AI module owned by 24501A0575 through a
  documented HTTP contract (see docs/coordination/24501A05B6.md).
* Prometheus metrics are exposed at `/metrics` for Grafana Cloud collection.
"""


def _metrics_authorized(request: Request, token: str | None) -> bool:
    if not token:
        return True
    auth_header = request.headers.get("Authorization", "")
    candidate = ""
    if auth_header.lower().startswith("bearer "):
        candidate = auth_header[7:].strip()
    if not candidate:
        candidate = request.headers.get("X-Metrics-Token", "").strip()
    return bool(candidate) and hmac.compare_digest(candidate, token)


def _engine_auth_bridge(current_user: CurrentUser):
    from backend.eligibility.router import AuthenticatedUser

    return AuthenticatedUser(
        user_id=str(current_user["id"]),
        role=str(current_user.get("role") or "citizen"),
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        manager: DatabaseManager = application.state.db_manager
        storage: SupabaseStorage = application.state.storage
        connected = await manager.connect()
        SERVICE_UP.set(1 if connected else 0)
        DATABASE_UP.set(1 if connected else 0)
        if connected and hasattr(manager.gateway, "rpc"):
            application.state.rate_limiter.set_rpc_caller(manager.gateway.rpc)
        if connected:
            try:
                await storage.ensure_bucket()
            except Exception as exc:  # noqa: BLE001
                logger.warning("Storage bucket verification skipped (%s)", type(exc).__name__)
            if settings.auto_seed_schemes:
                try:
                    inserted = await seed_schemes(manager.gateway)
                    if inserted:
                        logger.info("Seeded %s default schemes", inserted)
                except Exception as exc:  # noqa: BLE001
                    logger.warning("Scheme seeding skipped (%s)", type(exc).__name__)
        try:
            yield
        finally:
            await manager.close()
            SERVICE_UP.set(0)
            DATABASE_UP.set(0)

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=API_DESCRIPTION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    db_manager = DatabaseManager(settings)
    app.state.settings = settings
    app.state.db_manager = db_manager
    app.state.auth_adapter = SupabaseAuthAdapter(settings)
    app.state.storage = SupabaseStorage(db_manager.client_manager, settings)
    app.state.ai_service = HybridAIService(settings)
    app.state.rate_limiter = RateLimiter()

    # Added inner -> outer so CorrelationIdMiddleware executes first.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allow_origins,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=settings.cors_allow_methods,
        allow_headers=settings.cors_allow_headers,
    )
    app.add_middleware(SecurityHeadersMiddleware)
    if settings.metrics_enabled:
        app.add_middleware(PrometheusMiddleware)
    app.add_middleware(CorrelationIdMiddleware)

    # ------------------------------------------------------------------
    # Exception handlers: consistent {"detail", "error_code"} shape and
    # no leakage of stack traces, document contents, SQL, or credentials.
    # ------------------------------------------------------------------
    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "error_code": exc.error_code},
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # Deliberately omit the "input" field so passwords/upload data are not echoed.
        errors = [
            {
                "loc": [str(part) for part in error.get("loc", [])],
                "msg": error.get("msg", "Invalid value"),
                "type": error.get("type", "value_error"),
            }
            for error in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={"detail": errors, "error_code": "validation_error"},
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        detail = exc.detail if isinstance(exc.detail, str) else "Request failed"
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": detail, "error_code": f"http_{exc.status_code}"},
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(DatabaseUnavailableError)
    async def db_error_handler(
        request: Request, exc: DatabaseUnavailableError
    ) -> JSONResponse:
        logger.error(
            "Supabase operation failed on %s %s (%s)",
            request.method,
            request.url.path,
            exc.error_code,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "error_code": exc.error_code},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            "Unhandled error on %s %s (%s)",
            request.method,
            request.url.path,
            type(exc).__name__,
        )
        return JSONResponse(
            status_code=500,
            content={
                "detail": "An internal server error occurred",
                "error_code": "internal_error",
            },
        )

    app.include_router(api_router, prefix=settings.api_v1_prefix)

    # Mount the deterministic Eligibility Engine router under /api/v1/engine
    # using the core Supabase JWT authentication dependency.
    try:
        from backend.eligibility.router import create_eligibility_router

        app.include_router(
            create_eligibility_router(
                auth_dependency=_engine_auth_bridge,
                prefix=f"{settings.api_v1_prefix}/engine",
            )
        )
    except ImportError as exc:
        logger.debug("Deterministic eligibility engine router not mounted: %s", exc)

    @app.get("/", tags=["Health"], summary="Service information")
    async def root() -> dict:
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "docs": "/docs",
            "health": "/health",
            "metrics": "/metrics" if settings.metrics_enabled else None,
            "api_prefix": settings.api_v1_prefix,
            "database_backend": "supabase",
        }

    @app.get("/health", tags=["Health"], summary="Health check")
    async def health(request: Request) -> dict:
        manager: DatabaseManager = request.app.state.db_manager
        db_ok = await manager.ping()
        ocr_ok = False
        ocr_languages: list[str] = []
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                ocr_response = await client.get(f"{settings.ocr_service_url.rstrip('/')}/health")
            if ocr_response.is_success:
                ocr_status = ocr_response.json()
                ocr_languages = ocr_status.get("languages", [])
                ocr_ok = (
                    ocr_status.get("status") == "ok"
                    and {"eng", "hin", "tel"}.issubset(set(ocr_languages))
                )
        except (httpx.HTTPError, ValueError):
            ocr_ok = False
        SERVICE_UP.set(1 if db_ok else 0)
        DATABASE_UP.set(1 if db_ok else 0)
        return {
            "status": "ok" if db_ok else "degraded",
            "service": settings.app_name,
            "version": settings.app_version,
            "environment": settings.app_env,
            "database": "connected" if db_ok else "unavailable",
            "database_backend": "supabase",
            "ocr": "ready" if ocr_ok else "unavailable",
            "ocr_languages": ocr_languages,
        }

    @app.get("/ready", tags=["Health"], summary="Production readiness check")
    async def readiness(request: Request, response: Response) -> dict:
        manager: DatabaseManager = request.app.state.db_manager
        db_ok = await manager.ping()
        ocr_ok = False
        languages: list[str] = []
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                ocr_response = await client.get(f"{settings.ocr_service_url.rstrip('/')}/health")
            if ocr_response.is_success:
                payload = ocr_response.json()
                languages = payload.get("languages", [])
                ocr_ok = payload.get("status") == "ok" and {"eng", "hin", "tel"}.issubset(set(languages))
        except (httpx.HTTPError, ValueError):
            ocr_ok = False
        response.status_code = 200 if db_ok and ocr_ok else 503
        return {
            "status": "ready" if db_ok and ocr_ok else "not_ready",
            "database": "connected" if db_ok else "unavailable",
            "ocr": "ready" if ocr_ok else "unavailable",
            "ocr_languages": languages,
        }

    if settings.metrics_enabled:
        @app.get(
            "/metrics",
            include_in_schema=False,
            summary="Prometheus metrics scrape endpoint",
        )
        async def metrics(request: Request) -> Response:
            if not _metrics_authorized(request, settings.metrics_token):
                return JSONResponse(
                    status_code=401,
                    content={
                        "detail": "Metrics authentication required",
                        "error_code": "metrics_unauthorized",
                    },
                    headers={"WWW-Authenticate": "Bearer"},
                )
            manager: DatabaseManager = request.app.state.db_manager
            await refresh_shared_active_user_count(manager.gateway)
            try:
                REGISTERED_USERS.set(await UserRepository(manager.gateway).count())
            except Exception as exc:  # noqa: BLE001 - metrics scrape must not take down service
                logger.debug("Registered-user gauge refresh skipped (%s)", type(exc).__name__)
            return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

    return app


app = create_app()
