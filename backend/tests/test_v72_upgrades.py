"""V7.2 regression and upgrade tests: Compare, Form Assistant, Dynamic Eligibility, Admin RBAC."""

from __future__ import annotations

import pytest
from httpx import AsyncClient
from tests.helpers import register_and_headers


@pytest.mark.asyncio
async def test_compare_handles_incomplete_scheme_fields(client: AsyncClient, db) -> None:
    _, headers = await register_and_headers(client, email="v72.compare@example.com")
    await db["schemes"].insert_many(
        [
            {
                "id": "11111111-1111-4111-8111-111111111101",
                "slug": "v72-incomplete-a",
                "name": "Incomplete Scheme A",
                "category": "Education",
                "ministry": None,
                "level": "state",
                "state": "Andhra Pradesh",
                "required_documents": [],
                "eligibility_rules": {},
            },
            {
                "id": "11111111-1111-4111-8111-111111111102",
                "slug": "v72-incomplete-b",
                "name": "Incomplete Scheme B",
                "category": "Agriculture",
                "ministry": "Ministry of Agriculture",
                "level": "central",
                "state": "central",
                "benefit_summary": "Rs. 6000 per year",
                "required_documents": ["Aadhaar Card"],
                "eligibility_rules": {"requires_farmer": True},
            },
        ]
    )
    resp = await client.get(
        "/api/v1/schemes/compare",
        params={"ids": "v72-incomplete-a,v72-incomplete-b"},
        headers=headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["count"] == 2
    matrix = data["analysis"]["field_matrix"]
    assert matrix["11111111-1111-4111-8111-111111111101"]["ministry"]["status"] == "not_available_in_source"
    assert matrix["11111111-1111-4111-8111-111111111101"]["required_documents"]["status"] == "not_available_in_source"
    assert matrix["11111111-1111-4111-8111-111111111102"]["official_url"]["status"] == "not_available_in_source"


@pytest.mark.asyncio
async def test_form_assistant_extract_maps_vault_and_explains_fields(client: AsyncClient, db) -> None:
    reg, headers = await register_and_headers(client, email="v72.forms@example.com")
    user = reg["user"]
    await db["documents"].insert_one(
        {
            "id": "22222222-2222-4222-8222-222222222201",
            "user_id": user["id"],
            "file_name": "income-cert.pdf",
            "document_type": "income_certificate",
            "status": "processed",
            "extracted_data": {"Name": "Sita Devi", "Annual Income": "95000", "District": "Guntur"},
        }
    )
    resp = await client.post(
        "/api/v1/forms/extract",
        data={
            "form_name": "AP Post-Matric Scholarship Form",
            "form_text": "Applicant full_name, annual_income, district, bank_account",
            "language": "te",
        },
        headers=headers,
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["form_structure"]["form_title"]
    mapped = {m["field_key"]: m for m in body["mapped_fields"]}
    assert mapped["full_name"]["value"] == "Sita Devi"
    assert mapped["full_name"]["status"] == "EXACT_FIELD_MATCH_FROM_DOCUMENT"
    assert mapped["full_name"]["confidence"] == 1.0
    assert mapped["annual_income"]["value"] == "95000"
    assert "ఆదాయ" in mapped["annual_income"]["explanation"]
    missing_keys = {m["field_key"] for m in body["missing_fields"]}
    assert "bank_account" in missing_keys


def test_form_field_definition_requires_an_exact_canonical_label() -> None:
    from app.api.v1.forms import _match_field_definition

    assert _match_field_definition("Applicant Name")["field_key"] == "full_name"
    assert _match_field_definition("Applicant Name, Date of Birth") is None


@pytest.mark.asyncio
async def test_dynamic_eligibility_marks_incomplete_source_records(client: AsyncClient, db) -> None:
    _, headers = await register_and_headers(client, email="v72.elig@example.com")
    await db["schemes"].insert_many(
        [
            {
                "id": "33333333-3333-4333-8333-333333333301",
                "slug": "v72-farmer-no-rules",
                "name": "Andhra Pradesh Farmer Input Subsidy",
                "category": "Agriculture",
                "state": "Andhra Pradesh",
                "level": "state",
                "eligibility_rules": {},
            },
            {
                "id": "33333333-3333-4333-8333-333333333302",
                "slug": "v72-student-with-rules",
                "name": "Andhra Pradesh Student Merit Scholarship",
                "category": "Education",
                "state": "Andhra Pradesh",
                "level": "state",
                "eligibility_rules": {"requires_student": True, "max_annual_income": 250000},
            },
        ]
    )
    resp = await client.post(
        "/api/v1/eligibility/assess",
        json={
            "profile_override": {
                "age": 20,
                "annual_income": 120000,
                "state": "Andhra Pradesh",
                "is_student": True,
                "beneficiary_categories": ["student"],
            }
        },
        headers=headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["data_completeness"]["with_structured_rules"] >= 1
    by_slug = {a["scheme_slug"]: a for a in data["assessments"]}
    assert by_slug["v72-student-with-rules"]["detail_status"] == "LIKELY_ELIGIBLE"
    assert by_slug["v72-student-with-rules"]["eligible"] is True
    assert by_slug["v72-farmer-no-rules"]["detail_status"] == "SOURCE_DATA_INCOMPLETE"
    assert by_slug["v72-farmer-no-rules"]["eligible"] is False


@pytest.mark.asyncio
async def test_admin_monitoring_denies_regular_citizen(client: AsyncClient) -> None:
    _, headers = await register_and_headers(client, email="v72.nonadmin@example.com")
    resp = await client.get("/api/v1/admin/monitoring/overview", headers=headers)
    assert resp.status_code == 403
