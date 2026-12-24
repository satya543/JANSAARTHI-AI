"""Tests verifying compatibility with 24501A05B6 backend AIServiceProtocol."""

from __future__ import annotations

import base64
from pathlib import Path
from fastapi.testclient import TestClient

from ai_engine.api.app import create_app
from ai_engine.api.service import AIEngineService
from ai_engine.rag import LocalVectorStore, RAGPipeline


def test_backend_compat_document_endpoints(sample_scheme_pdf: Path):
    service = AIEngineService(
        rag_pipeline=RAGPipeline(vector_store=LocalVectorStore())
    )
    client = TestClient(create_app(service=service))
    b64 = base64.b64encode(sample_scheme_pdf.read_bytes()).decode("ascii")

    base_payload = {
        "document_id": "be-doc-1",
        "filename": sample_scheme_pdf.name,
        "content_type": "application/pdf",
        "content_base64": b64,
        "language": "en",
    }

    proc = client.post("/api/ai/documents/process", json=base_payload)
    assert proc.status_code == 200
    assert proc.json()["document_type"] == "government_notification"
    assert "extracted_data" in proc.json()

    qa = client.post(
        "/api/ai/documents/qa",
        json={**base_payload, "question": "What is the last date?"},
    )
    assert qa.status_code == 200
    assert "31-03-2025" in qa.json()["answer"]
    assert len(qa.json()["sources"]) >= 1

    summ = client.post("/api/ai/documents/summarize", json=base_payload)
    assert summ.status_code == 200
    assert summ.json()["summary"] != ""

    expl = client.post(
        "/api/ai/documents/explain",
        json={**base_payload, "target_language": "en", "reading_level": "simple"},
    )
    assert expl.status_code == 200
    assert expl.json()["explanation"] != ""

    ext = client.post(
        "/api/ai/documents/extract",
        json={**base_payload, "fields": ["requiredDocuments", "nonExistentField"]},
    )
    assert ext.status_code == 200
    assert "nonExistentField" in ext.json()["missing_fields"]
