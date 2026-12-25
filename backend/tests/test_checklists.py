"""Document checklist endpoint tests."""

from __future__ import annotations

from app.core.exceptions import AIServiceError
from tests.helpers import register_and_headers, upload_document


async def test_generate_checklist_with_partial_documents(client, seeded_db):
    _, headers = await register_and_headers(client, email="checklist@example.com")
    aadhaar = await upload_document(client, headers, document_type="aadhaar")
    land = await upload_document(
        client,
        headers,
        filename="land.pdf",
        document_type="land_record",
    )

    response = await client.post(
        "/api/v1/checklists/generate",
        headers=headers,
        json={"scheme_id": "pm-kisan"},
    )
    assert response.status_code == 201, response.text
    checklist = response.json()
    assert checklist["scheme_name"].startswith("Pradhan Mantri Kisan")
    assert checklist["application_id"] is None
    items = {item["document_type"]: item for item in checklist["items"]}
    assert set(items) == {"aadhaar", "land_record", "bank_passbook"}
    assert items["aadhaar"]["status"] == "provided"
    assert items["aadhaar"]["document_id"] == aadhaar["id"]
    assert items["land_record"]["status"] == "provided"
    assert items["land_record"]["document_id"] == land["id"]
    assert items["bank_passbook"]["status"] == "missing"
    assert items["bank_passbook"]["required"] is True
    assert checklist["completion_percentage"] == 66.67

    fetched = await client.get(
        f"/api/v1/checklists/{checklist['id']}", headers=headers
    )
    assert fetched.status_code == 200
    assert fetched.json()["id"] == checklist["id"]


async def test_generate_checklist_optional_and_complete(client, seeded_db):
    _, headers = await register_and_headers(client, email="checklist2@example.com")
    for doc_type, name in [
        ("aadhaar", "a.pdf"),
        ("marksheet", "m.pdf"),
        ("income_certificate", "i.pdf"),
    ]:
        await upload_document(client, headers, filename=name, document_type=doc_type)

    response = await client.post(
        "/api/v1/checklists/generate",
        headers=headers,
        json={"scheme_id": "national-scholarship-portal"},
    )
    assert response.status_code == 201
    checklist = response.json()
    assert checklist["completion_percentage"] == 100.0
    items = {item["document_type"]: item for item in checklist["items"]}
    # Optional caste certificate was not uploaded -> status "optional", not "missing".
    assert items["caste_certificate"]["required"] is False
    assert items["caste_certificate"]["status"] == "optional"
    assert items["aadhaar"]["status"] == "provided"


async def test_checklist_with_application_and_mismatch(client, seeded_db):
    _, headers = await register_and_headers(client, email="checklistapp@example.com")
    created = await client.post(
        "/api/v1/applications/", headers=headers, json={"scheme_id": "pm-kisan"}
    )
    app_id = created.json()["id"]

    linked = await client.post(
        "/api/v1/checklists/generate",
        headers=headers,
        json={"scheme_id": "pm-kisan", "application_id": app_id},
    )
    assert linked.status_code == 201
    assert linked.json()["application_id"] == app_id

    mismatch = await client.post(
        "/api/v1/checklists/generate",
        headers=headers,
        json={"scheme_id": "ayushman-bharat-pmjay", "application_id": app_id},
    )
    assert mismatch.status_code == 400
    assert mismatch.json()["error_code"] == "application_scheme_mismatch"

    _, other_headers = await register_and_headers(client, email="checklistother@example.com")
    foreign_app = await client.post(
        "/api/v1/checklists/generate",
        headers=other_headers,
        json={"scheme_id": "pm-kisan", "application_id": app_id},
    )
    assert foreign_app.status_code == 404


async def test_failed_document_not_counted_as_provided(client, seeded_db, fake_ai):
    _, headers = await register_and_headers(client, email="checklistfail@example.com")
    doc = await upload_document(client, headers, document_type="aadhaar")
    fake_ai.fail_with = AIServiceError("AI down")
    process = await client.post(
        f"/api/v1/documents/{doc['id']}/process", headers=headers
    )
    assert process.status_code == 502

    response = await client.post(
        "/api/v1/checklists/generate",
        headers=headers,
        json={"scheme_id": "pm-kisan"},
    )
    assert response.status_code == 201
    items = {item["document_type"]: item for item in response.json()["items"]}
    assert items["aadhaar"]["status"] == "missing"
    assert response.json()["completion_percentage"] == 0.0


async def test_checklist_errors_and_ownership(client, seeded_db):
    _, headers_a = await register_and_headers(client, email="checklista@example.com")
    _, headers_b = await register_and_headers(client, email="checklistb@example.com")

    generated = await client.post(
        "/api/v1/checklists/generate",
        headers=headers_a,
        json={"scheme_id": "pm-kisan"},
    )
    checklist_id = generated.json()["id"]

    assert (
        await client.get(f"/api/v1/checklists/{checklist_id}", headers=headers_b)
    ).status_code == 404
    missing_scheme = await client.post(
        "/api/v1/checklists/generate",
        headers=headers_a,
        json={"scheme_id": "unknown-scheme"},
    )
    assert missing_scheme.status_code == 404
    missing_checklist = await client.get(
        "/api/v1/checklists/00000000-0000-0000-0000-000000000000", headers=headers_a
    )
    assert missing_checklist.status_code == 404
    invalid_id = await client.get("/api/v1/checklists/not-an-id", headers=headers_a)
    assert invalid_id.status_code == 400
    unauth = await client.post(
        "/api/v1/checklists/generate", json={"scheme_id": "pm-kisan"}
    )
    assert unauth.status_code == 401
