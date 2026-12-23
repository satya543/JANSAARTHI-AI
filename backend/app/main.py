"""FastAPI application factory and entry point."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1 import api_router
from app.core.config import Settings, get_settings
from app.core.database import DatabaseManager
from app.core.exceptions import AppError, DatabaseUnavailableError
from app.core.rate_limit import RateLimiter
from app.services.ai_client import HttpAIService
from app.services.seed import seed_schemes

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

API_DESCRIPTION = """
Backend API for JANSAARTHI-AI — a government scheme discovery, eligibility,
document management and application tracking platform.

* All `/api/v1` endpoints except register/login require a Bearer JWT token.
* Uploaded documents are stored privately and are only accessible to their owner.
* AI features are delegated to the AI module owned by 24501A0575 through a
  documented HTTP contract (see docs/coordination/24501A05B6.md).
"""


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        manager: DatabaseManager = application.state.db_manager
        connected = await manager.connect()
        if connected and settings.auto_seed_schemes:
            try:
                inserted = await seed_schemes(manager.database)
                if inserted:
                    logger.info("Seeded %s default schemes", inserted)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Scheme seeding skipped (%s)", type(exc).__name__)
        try:
            yield
        finally:
            await manager.close()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=API_DESCRIPTION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    app.state.settings = settings
    app.state.db_manager = DatabaseManager(settings)
    app.state.ai_service = HttpAIService(settings)
    app.state.rate_limiter = RateLimiter()

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allow_origins,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=settings.cors_allow_methods,
        allow_headers=settings.cors_allow_headers,
    )

    # ------------------------------------------------------------------
    # Exception handlers: consistent {"detail", "error_code"} shape and
    # no leakage of stack traces, document contents or credentials.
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

    @app.exception_handler(PyMongoError)
    async def mongo_error_handler(request: Request, exc: PyMongoError) -> JSONResponse:
        logger.error(
            "MongoDB operation failed on %s %s (%s)",
            request.method,
            request.url.path,
            type(exc).__name__,
        )
        error = DatabaseUnavailableError("A database error occurred. Please try again later.")
        return JSONResponse(
            status_code=error.status_code,
            content={"detail": error.message, "error_code": error.error_code},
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

    @app.get("/", tags=["Health"], summary="Service information")
    async def root() -> dict:
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "docs": "/docs",
            "health": "/health",
            "api_prefix": settings.api_v1_prefix,
        }

    @app.get("/health", tags=["Health"], summary="Health check")
    async def health(request: Request) -> dict:
        manager: DatabaseManager = request.app.state.db_manager
        db_ok = await manager.ping()
        return {
            "status": "ok" if db_ok else "degraded",
            "service": settings.app_name,
            "version": settings.app_version,
            "environment": settings.app_env,
            "database": "connected" if db_ok else "unavailable",
        }

    return app


app = create_app()
