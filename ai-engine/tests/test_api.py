"""Phase 9 tests: FastAPI endpoints aligned with docs/API_CONTRACT.md."""

from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient

from ai_engine.api.app import create_app
from ai_engine.api.service import AIEngineService
from ai_engine.rag import LocalVectorStore, RAGPipeline


def test_fastapi_end_to_end_contract(
    sample_scheme_pdf: Path, updated_scheme_pdf: Path
):
    service = AIEngineService(
        rag_pipeline=RAGPipeline(vector_store=LocalVectorStore())
    )
    app = create_app(service=service)
    client = TestClient(app)

    # 1. Health check
    health = client.get("/api/ai/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    # 2. Ingest two PDFs
    with sample_scheme_pdf.open("rb") as f:
        r1 = client.post(
            "/api/ai/ingest",
            files={"file": (sample_scheme_pdf.name, f, "application/pdf")},
            data={"documentId": "api-doc-1", "schemeId": "PM-KISAN"},
        )
    assert r1.status_code == 200
    assert r1.json()["documentId"] == "api-doc-1"

    with updated_scheme_pdf.open("rb") as f:
        r2 = client.post(
            "/api/ai/ingest",
            files={"file": (updated_scheme_pdf.name, f, "application/pdf")},
            data={"documentId": "api-doc-2", "schemeId": "PM-KISAN"},
        )
    assert r2.status_code == 200

    # 3. Analyze document
    ana = client.post("/api/ai/analyze-document", json={"documentId": "api-doc-1"})
    assert ana.status_code == 200
    ana_data = ana.json()
    assert "summary" in ana_data
    assert "extractedFields" in ana_data
    assert "warnings" in ana_data

    # 4. Chat + History
    chat = client.post(
        "/api/ai/chat",
        json={
            "message": "What is the annual income limit?",
            "language": "en",
            "documentId": "api-doc-1",
        },
    )
    assert chat.status_code == 200
    chat_data = chat.json()
    assert "reply" in chat_data
    assert len(chat_data["citations"]) >= 1
    assert "conversationId" in chat_data

    hist = client.get("/api/ai/history")
    assert hist.status_code == 200
    assert len(hist.json()["conversations"]) == 1

    # 5. Compare documents
    comp = client.post(
        "/api/ai/compare",
        json={"documentIds": ["api-doc-1", "api-doc-2"]},
    )
    assert comp.status_code == 200
    assert len(comp.json()["contradictions"]) >= 1

    # 6. Draft letter
    draft = client.post(
        "/api/ai/draft-letter",
        json={"schemeName": "PM-KISAN", "documentId": "api-doc-1", "language": "hi"},
    )
    assert draft.status_code == 200
    assert "आवेदन" in draft.json()["letter_body"]

    # 7. Standardized error format on missing document
    err = client.post("/api/ai/analyze-document", json={"documentId": "does-not-exist"})
    assert err.status_code == 404
    err_data = err.json()
    assert err_data["success"] is False
    assert err_data["error"]["code"] == "DOCUMENT_NOT_FOUND"
