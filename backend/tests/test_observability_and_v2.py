"""Tests for Prometheus /metrics, correlation IDs, retries, and new API routes."""

from __future__ import annotations

import httpx
import pytest

from app.main import create_app
from app.schemas.ai import AICompareRequest, AIDraftLetterRequest
from app.services.ai_client import HttpAIService
from tests.helpers import PDF_BYTES, register_and_headers, upload_document


async def test_prometheus_metrics_exposed(client):
    await client.get("/health")
    resp = await client.get("/metrics")
    assert resp.status_code == 200
    assert "text/plain" in resp.headers["content-type"]
    body = resp.text
    for metric in (
        "jansaarthi_http_requests_total",
        "jansaarthi_http_request_duration_seconds",
        "jansaarthi_database_up",
        "jansaarthi_service_up",
    ):
        assert metric in body


async def test_prometheus_metrics_token_protection(settings):
    protected = settings.model_copy(update={"metrics_token": "super-secret-scrape-token"})
    application = create_app(protected)
    transport = httpx.ASGITransport(app=application)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        denied = await client.get("/metrics")
        assert denied.status_code == 401
        wrong = await client.get("/metrics", headers={"Authorization": "Bearer wrong"})
        assert wrong.status_code == 401
        allowed = await client.get(
            "/metrics", headers={"Authorization": "Bearer super-secret-scrape-token"}
        )
        assert allowed.status_code == 200
        allowed_header = await client.get(
            "/metrics", headers={"X-Metrics-Token": "super-secret-scrape-token"}
        )
        assert allowed_header.status_code == 200


async def test_correlation_id_propagated_and_generated(client):
    generated = await client.get("/health")
    assert generated.headers.get("x-request-id")

    echoed = await client.get("/health", headers={"X-Request-ID": "req-abc-123"})
    assert echoed.headers.get("x-request-id") == "req-abc-123"


async def test_ai_client_retries_on_transient_error(settings):
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(503, json={"detail": "busy"})
        return httpx.Response(
            200,
            json={
                "versions": [{"document_id": "a"}, {"document_id": "b"}],
                "legal_applicability_notice": "check latest",
                "summary": "ok",
            },
        )

    retrying_settings = settings.model_copy(
        update={"ai_service_max_retries": 2, "ai_service_backoff_seconds": 0.0}
    )
    service = HttpAIService(retrying_settings, transport=httpx.MockTransport(handler))
    result = await service.compare_documents(AICompareRequest(document_ids=["a", "b"]))
    assert attempts == 2
    assert result.summary == "ok"


async def test_ai_client_draft_letter_maps_camel_case(settings):
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        import json

        captured["path"] = request.url.path
        captured["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "subject": "Application for PM-KISAN",
                "letter_body": "Respected Sir/Madam...",
                "language": "hi",
            },
        )

    service = HttpAIService(settings, transport=httpx.MockTransport(handler))
    result = await service.draft_letter(
        AIDraftLetterRequest(scheme_name="PM-KISAN", language="hi")
    )
    assert captured["path"] == "/api/v1/draft-letter"
    assert captured["body"]["schemeName"] == "PM-KISAN"
    assert result.language == "hi"


async def test_document_replace_versions_compare_checklist_update_and_chat_delete(
    client, seeded_db, fake_ai
):
    _, headers = await register_and_headers(client, email="extra@example.com")
    doc = await upload_document(client, headers)
    doc2 = await upload_document(client, headers, filename="income.pdf", document_type="income_certificate")

    replaced = await client.put(
        f"/api/v1/documents/{doc['id']}/replace",
        headers=headers,
        files={"file": ("aadhaar_v2.pdf", PDF_BYTES, "application/pdf")},
        data={"document_type": "aadhaar", "change_note": "Updated scan"},
    )
    assert replaced.status_code == 200
    versions = await client.get(f"/api/v1/documents/{doc['id']}/versions", headers=headers)
    assert versions.status_code == 200
    assert len(versions.json()) >= 2

    compared = await client.post(
        "/api/v1/documents/compare",
        headers=headers,
        json={"document_ids": [doc["id"], doc2["id"]]},
    )
    assert compared.status_code == 200
    assert compared.json()["summary"] == "Documents compared successfully."

    checklist = await client.post(
        "/api/v1/checklists/generate",
        headers=headers,
        json={"scheme_id": "pm-kisan"},
    )
    assert checklist.status_code == 201
    cid = checklist.json()["id"]

    updated = await client.patch(
        f"/api/v1/checklists/{cid}/items",
        headers=headers,
        json={"document_type": "land_record", "status": "provided"},
    )
    assert updated.status_code == 200
    exported = await client.get(f"/api/v1/checklists/{cid}/export", headers=headers)
    assert exported.status_code == 200
    assert exported.json()["scheme_id"]

    chat = await client.post(
        "/api/v1/chat/query",
        headers=headers,
        json={"message": "Tell me about PM-KISAN"},
    )
    assert chat.status_code == 200
    sid = chat.json()["session_id"]

    deleted = await client.delete(f"/api/v1/chat/sessions/{sid}", headers=headers)
    assert deleted.status_code == 200
    history = await client.get("/api/v1/chat/history", headers=headers)
    assert history.json()["total"] == 0
