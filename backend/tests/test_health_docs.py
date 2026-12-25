"""Health, Swagger/OpenAPI, metrics, and Supabase-unavailable behavior tests."""

from __future__ import annotations

import httpx

from app.core.config import Settings
from app.main import create_app


async def test_root_health_and_swagger(client):
    root = await client.get("/")
    assert root.status_code == 200
    assert root.json()["docs"] == "/docs"
    assert root.json()["api_prefix"] == "/api/v1"
    assert root.json()["database_backend"] == "supabase"

    health = await client.get("/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "degraded"
    assert body["database"] == "unavailable"
    assert body["database_backend"] == "supabase"

    docs = await client.get("/docs")
    assert docs.status_code == 200
    assert "text/html" in docs.headers["content-type"]
    assert "swagger" in docs.text.lower()

    schema = await client.get("/openapi.json")
    assert schema.status_code == 200
    openapi = schema.json()
    expected_paths = [
        "/api/v1/auth/register",
        "/api/v1/auth/login",
        "/api/v1/auth/logout",
        "/api/v1/auth/me",
        "/api/v1/users/me",
        "/api/v1/documents/upload",
        "/api/v1/documents/",
        "/api/v1/documents/compare",
        "/api/v1/documents/{document_id}",
        "/api/v1/documents/{document_id}/download",
        "/api/v1/documents/{document_id}/status",
        "/api/v1/documents/{document_id}/versions",
        "/api/v1/documents/{document_id}/replace",
        "/api/v1/documents/{document_id}/process",
        "/api/v1/documents/{document_id}/ask",
        "/api/v1/documents/{document_id}/summarize",
        "/api/v1/documents/{document_id}/explain",
        "/api/v1/documents/{document_id}/extract",
        "/api/v1/schemes/",
        "/api/v1/schemes/compare",
        "/api/v1/schemes/{scheme_id}",
        "/api/v1/schemes/{scheme_id}/sources",
        "/api/v1/eligibility/assess",
        "/api/v1/eligibility/history",
        "/api/v1/eligibility/{assessment_id}",
        "/api/v1/applications/",
        "/api/v1/applications/{application_id}",
        "/api/v1/chat/query",
        "/api/v1/chat/history",
        "/api/v1/chat/sessions/{session_id}",
        "/api/v1/checklists/generate",
        "/api/v1/checklists/{checklist_id}",
        "/api/v1/checklists/{checklist_id}/items",
        "/api/v1/checklists/{checklist_id}/export",
        "/api/v1/notifications/",
    ]
    for path in expected_paths:
        assert path in openapi["paths"], path
    assert "BearerAuth" in openapi["components"]["securitySchemes"]


async def test_protected_endpoints_return_503_without_database(settings: Settings):
    application = create_app(settings)
    transport = httpx.ASGITransport(app=application)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        register = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "nodb@example.com",
                "password": "StrongPass123",
                "full_name": "No DB User",
            },
        )
        assert register.status_code == 503
        assert register.json()["error_code"] == "database_unavailable"

        schemes = await client.get(
            "/api/v1/schemes/", headers={"Authorization": "Bearer dummy"}
        )
        assert schemes.status_code == 503
        assert schemes.json()["error_code"] == "database_unavailable"

        assert (await client.get("/health")).status_code == 200
        assert (await client.get("/docs")).status_code == 200


async def test_lifespan_starts_when_supabase_is_unreachable(settings: Settings):
    unreachable = settings.model_copy(
        update={
            "supabase_url": "http://127.0.0.1:1",
            "supabase_service_role_key": "dummy-key",
            "supabase_anon_key": "dummy-anon",
            "supabase_timeout_seconds": 0.5,
        }
    )
    application = create_app(unreachable)
    async with application.router.lifespan_context(application):
        transport = httpx.ASGITransport(app=application)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://testserver"
        ) as client:
            health = await client.get("/health")
            assert health.status_code == 200
            assert health.json()["status"] == "degraded"
            assert health.json()["database"] == "unavailable"
            assert (await client.get("/openapi.json")).status_code == 200
