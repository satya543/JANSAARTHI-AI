"""Document upload, ownership, validation and AI endpoint tests."""

from __future__ import annotations

import base64
from uuid import uuid4

from app.core.exceptions import AIServiceError, AIServiceTimeoutError
from tests.helpers import (
    PDF_BYTES,
    auth_headers,
    register_and_headers,
    upload_document,
)


async def test_upload_list_get_delete_document(client, fake_storage):
    data, headers = await register_and_headers(client, email="docs@example.com")
    created = await upload_document(client, headers)
    doc_id = created["id"]

    assert created["original_filename"] == "aadhaar.pdf"
    assert created["content_type"] == "application/pdf"
    assert created["document_type"] == "aadhaar"
    assert created["status"] == "uploaded"
    assert created["size_bytes"] == len(PDF_BYTES)
    assert len(created["sha256"]) == 64
    assert "storage_path" not in created
    assert "stored_filename" not in created

    # File is stored privately under <user_id>/<document_id>/<uuid>.pdf in Supabase Storage
    prefix = f"{data['user']['id']}/{doc_id}/"
    stored_keys = [k for k in fake_storage.objects if k.startswith(prefix)]
    assert len(stored_keys) == 1
    assert not stored_keys[0].endswith("aadhaar.pdf")

    # Uploaded documents are never publicly served.
    public = await client.get(f"/uploads/{stored_keys[0]}")
    assert public.status_code == 404

    # Signed download URL works for owner.
    dl = await client.get(f"/api/v1/documents/{doc_id}/download", headers=headers)
    assert dl.status_code == 200
    assert dl.json()["fileUrl"].startswith("https://test-project.supabase.co/storage/v1/object/sign/")

    # Processing status & version history endpoints work.
    status_resp = await client.get(f"/api/v1/documents/{doc_id}/status", headers=headers)
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] == "uploaded"

    versions = await client.get(f"/api/v1/documents/{doc_id}/versions", headers=headers)
    assert versions.status_code == 200
    assert len(versions.json()) == 1
    assert versions.json()[0]["version_number"] == 1

    listing = await client.get("/api/v1/documents/", headers=headers)
    assert listing.status_code == 200
    page = listing.json()
    assert page["total"] == 1
    assert page["items"][0]["id"] == doc_id
    assert page["page"] == 1 and page["pages"] == 1

    fetched = await client.get(f"/api/v1/documents/{doc_id}", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["id"] == doc_id

    deleted = await client.delete(f"/api/v1/documents/{doc_id}", headers=headers)
    assert deleted.status_code == 200
    assert "deleted" in deleted.json()["message"].lower()
    assert stored_keys[0] not in fake_storage.objects

    after = await client.get(f"/api/v1/documents/{doc_id}", headers=headers)
    assert after.status_code == 404
    assert after.json()["error_code"] == "document_not_found"


async def test_list_filters_and_pagination(client):
    data, headers = await register_and_headers(client, email="filters@example.com")
    await upload_document(client, headers, document_type="aadhaar")
    await upload_document(
        client,
        headers,
        filename="pan.png",
        content=b"\x89PNG\r\n\x1a\n" + b"\x00" * 40,
        content_type="image/png",
        document_type="pan",
    )
    filtered = await client.get(
        "/api/v1/documents/?document_type=pan&status=uploaded", headers=headers
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["document_type"] == "pan"

    invalid_filter = await client.get(
        "/api/v1/documents/?document_type=invalid", headers=headers
    )
    assert invalid_filter.status_code == 422


async def test_upload_validation(client, settings):
    data, headers = await register_and_headers(client, email="upload@example.com")

    wrong_type = await client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert wrong_type.status_code == 415
    assert wrong_type.json()["error_code"] == "unsupported_file_type"

    fake_pdf = await client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("fake.pdf", b"not a pdf at all", "application/pdf")},
    )
    assert fake_pdf.status_code == 415
    assert fake_pdf.json()["error_code"] == "invalid_file_signature"

    empty = await client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )
    assert empty.status_code == 400
    assert empty.json()["error_code"] == "empty_file"

    oversized_content = b"%PDF-" + b"0" * settings.max_upload_size_bytes
    oversized = await client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("big.pdf", oversized_content, "application/pdf")},
    )
    assert oversized.status_code == 413
    assert oversized.json()["error_code"] == "file_too_large"

    bad_doc_type = await client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("ok.pdf", PDF_BYTES, "application/pdf")},
        data={"document_type": "not_a_type"},
    )
    assert bad_doc_type.status_code == 422

    # Nothing should have been persisted from failed uploads.
    listing = await client.get("/api/v1/documents/", headers=headers)
    assert listing.json()["total"] == 0


async def test_upload_sanitizes_filename(client, fake_storage):
    data, headers = await register_and_headers(client, email="traversal@example.com")
    response = await client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("../../../evil name.pdf", PDF_BYTES, "application/pdf")},
    )
    assert response.status_code == 201
    body = response.json()
    assert "/" not in body["original_filename"]
    assert ".." not in body["original_filename"]
    assert body["original_filename"] == "evil name.pdf"
    # Stored object path remains inside the user's namespace.
    prefix = f"{data['user']['id']}/"
    stored = [k for k in fake_storage.objects if k.startswith(prefix)]
    assert len(stored) == 1
    assert ".." not in stored[0]


async def test_document_ownership_isolation(client):
    _, headers_a = await register_and_headers(client, email="owner@example.com")
    _, headers_b = await register_and_headers(client, email="other@example.com")
    doc = await upload_document(client, headers_a)

    assert (
        await client.get(f"/api/v1/documents/{doc['id']}", headers=headers_b)
    ).status_code == 404
    assert (
        await client.delete(f"/api/v1/documents/{doc['id']}", headers=headers_b)
    ).status_code == 404
    list_b = await client.get("/api/v1/documents/", headers=headers_b)
    assert list_b.json()["total"] == 0
    # Still accessible to the owner.
    assert (
        await client.get(f"/api/v1/documents/{doc['id']}", headers=headers_a)
    ).status_code == 200


async def test_invalid_document_identifiers(client):
    _, headers = await register_and_headers(client, email="ids@example.com")
    invalid = await client.get("/api/v1/documents/not-a-uuid", headers=headers)
    assert invalid.status_code == 400
    assert invalid.json()["error_code"] == "invalid_id"

    missing = await client.get(f"/api/v1/documents/{uuid4()}", headers=headers)
    assert missing.status_code == 404


async def test_document_endpoints_require_auth(client):
    assert (await client.get("/api/v1/documents/")).status_code == 401
    assert (
        await client.post(
            "/api/v1/documents/upload",
            files={"file": ("x.pdf", PDF_BYTES, "application/pdf")},
        )
    ).status_code == 401


# ---------------------------------------------------------------------------
# AI endpoints
# ---------------------------------------------------------------------------


async def test_ai_processing_success(client, fake_ai, db):
    _, headers = await register_and_headers(client, email="ai-process@example.com")
    doc = await upload_document(client, headers)

    response = await client.post(
        f"/api/v1/documents/{doc['id']}/process",
        headers=headers,
        json={"language": "hi"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["document_id"] == doc["id"]
    assert body["status"] == "processed"
    assert body["ai_metadata"]["document_type"] == "aadhaar"
    assert body["ai_metadata"]["confidence"] == 0.92
    assert body["ai_metadata"]["extracted_data"]["name"] == "Test Citizen"

    stored = await client.get(f"/api/v1/documents/{doc['id']}", headers=headers)
    assert stored.json()["status"] == "processed"
    assert stored.json()["ai_metadata"]["provider"] == "fake-ai"

    assert len(fake_ai.calls) == 1
    method, payload = fake_ai.calls[0]
    assert method == "process_document"
    assert payload.language == "hi"
    assert base64.b64decode(payload.content_base64) == PDF_BYTES

    # Calling without a body also works and marks the document processed.
    again = await client.post(
        f"/api/v1/documents/{doc['id']}/process", headers=headers
    )
    assert again.status_code == 200
    assert fake_ai.calls[-1][1].language == "en"


async def test_document_question_answer_summary_explanation_extraction(client, fake_ai):
    _, headers = await register_and_headers(client, email="ai-all@example.com")
    doc = await upload_document(client, headers)
    doc_id = doc["id"]

    asked = await client.post(
        f"/api/v1/documents/{doc_id}/ask",
        headers=headers,
        json={"question": "What is the name?", "language": "en"},
    )
    assert asked.status_code == 200, asked.text
    assert asked.json()["answer"] == "Answer to: What is the name?"
    assert asked.json()["document_id"] == doc_id
    assert asked.json()["sources"] == ["page 1"]

    summarized = await client.post(
        f"/api/v1/documents/{doc_id}/summarize",
        headers=headers,
        json={"language": "hi", "max_length": 200},
    )
    assert summarized.status_code == 200
    assert summarized.json()["summary"] == "This is a short summary."
    assert summarized.json()["language"] == "hi"
    assert fake_ai.calls[-1][1].max_length == 200

    explained = await client.post(
        f"/api/v1/documents/{doc_id}/explain",
        headers=headers,
        json={"target_language": "te", "reading_level": "simple"},
    )
    assert explained.status_code == 200
    assert explained.json()["target_language"] == "te"
    assert explained.json()["explanation"] == "Simple explanation of the document."

    extracted = await client.post(
        f"/api/v1/documents/{doc_id}/extract",
        headers=headers,
        json={"fields": ["name", "dob"]},
    )
    assert extracted.status_code == 200
    assert extracted.json()["extracted_data"] == {"name": "value", "dob": "value"}
    assert extracted.json()["missing_fields"] == []

    # Validation
    empty_question = await client.post(
        f"/api/v1/documents/{doc_id}/ask", headers=headers, json={"question": ""}
    )
    assert empty_question.status_code == 422
    bad_level = await client.post(
        f"/api/v1/documents/{doc_id}/explain",
        headers=headers,
        json={"target_language": "hi", "reading_level": "invalid"},
    )
    assert bad_level.status_code == 422


async def test_ai_failures_and_timeouts(client, fake_ai, db):
    _, headers = await register_and_headers(client, email="ai-fail@example.com")
    doc = await upload_document(client, headers)
    doc_id = doc["id"]

    fake_ai.fail_with = AIServiceError("AI module down")
    failed = await client.post(f"/api/v1/documents/{doc_id}/process", headers=headers)
    assert failed.status_code == 502
    assert failed.json()["error_code"] == "ai_service_error"
    stored = await client.get(f"/api/v1/documents/{doc_id}", headers=headers)
    assert stored.json()["status"] == "failed"

    ask_failed = await client.post(
        f"/api/v1/documents/{doc_id}/ask",
        headers=headers,
        json={"question": "Any question?"},
    )
    assert ask_failed.status_code == 502
    assert ask_failed.json()["error_code"] == "ai_service_error"

    fake_ai.fail_with = AIServiceTimeoutError()
    timeout = await client.post(f"/api/v1/documents/{doc_id}/summarize", headers=headers)
    assert timeout.status_code == 504
    assert timeout.json()["error_code"] == "ai_service_timeout"

    timeout_process = await client.post(
        f"/api/v1/documents/{doc_id}/process", headers=headers
    )
    assert timeout_process.status_code == 504
    stored = await client.get(f"/api/v1/documents/{doc_id}", headers=headers)
    assert stored.json()["status"] == "failed"


async def test_ai_endpoints_enforce_ownership(client, fake_ai):
    _, headers_a = await register_and_headers(client, email="ai-owner@example.com")
    _, headers_b = await register_and_headers(client, email="ai-other@example.com")
    doc = await upload_document(client, headers_a)

    for path, payload in [
        ("process", {}),
        ("ask", {"question": "hi"}),
        ("summarize", {}),
        ("explain", {"target_language": "hi"}),
        ("extract", {}),
    ]:
        response = await client.post(
            f"/api/v1/documents/{doc['id']}/{path}", headers=headers_b, json=payload
        )
        assert response.status_code == 404, path
        assert response.json()["error_code"] == "document_not_found"
    assert fake_ai.calls == []


async def test_ai_processing_missing_file_returns_404(client, fake_ai, fake_storage):
    _, headers = await register_and_headers(client, email="ai-missing@example.com")
    doc = await upload_document(client, headers)
    fake_storage.objects.clear()
    response = await client.post(f"/api/v1/documents/{doc['id']}/process", headers=headers)
    assert response.status_code == 404
    assert response.json()["error_code"] == "document_file_missing"
    assert fake_ai.calls == []
