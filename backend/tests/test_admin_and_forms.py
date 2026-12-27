"""Tests for Admin RBAC, Monitoring APIs, AI Usage Service, and Form Assistant."""

from __future__ import annotations

from app.core.config import Settings
from app.services.ai_usage_service import AIUsageService
from tests.helpers import DEFAULT_PASSWORD, auth_headers, register_user


async def test_citizen_denied_admin_monitoring_and_admin_allowed(client, db):
    citizen = await register_user(client, email="cit@example.com")
    cit_headers = auth_headers(citizen["access_token"])

    # Citizen must be rejected with 403 on admin monitoring endpoints
    r_forbidden = await client.get("/api/v1/admin/monitoring/overview", headers=cit_headers)
    assert r_forbidden.status_code == 403

    # Unauthenticated must be rejected with 401
    r_unauth = await client.get("/api/v1/admin/monitoring/overview")
    assert r_unauth.status_code == 401

    # Promote an admin user in DB and log in via /admin/auth/login
    await register_user(client, email="admin@jansaarthi.in")
    await db["users"].update_one({"email": "admin@jansaarthi.in"}, {"$set": {"role": "admin"}})

    r_login = await client.post(
        "/api/v1/admin/auth/login",
        json={"email": "admin@jansaarthi.in", "password": DEFAULT_PASSWORD},
    )
    assert r_login.status_code == 200, r_login.text
    admin_headers = auth_headers(r_login.json()["access_token"])

    for path in [
        "/api/v1/admin/monitoring/overview",
        "/api/v1/admin/monitoring/metrics",
        "/api/v1/admin/monitoring/requests",
        "/api/v1/admin/monitoring/tokens",
        "/api/v1/admin/monitoring/costs",
        "/api/v1/admin/monitoring/services",
        "/api/v1/admin/monitoring/alerts",
        "/api/v1/admin/monitoring/health",
    ]:
        resp = await client.get(path, headers=admin_headers)
        assert resp.status_code == 200, f"{path} failed: {resp.text}"


async def test_ai_usage_service_and_cost_estimation(db):
    settings = Settings(_env_file=None, app_env="test")
    svc = AIUsageService(db, settings)
    rec = await svc.record_usage(
        provider="gemini",
        model="gemini-2.5-flash-lite",
        category="rag_chat",
        endpoint="/api/v1/chat/query",
        input_tokens=1000,
        output_tokens=500,
        is_estimated=False,
        latency_ms=145,
        success=True,
    )
    assert rec["total_tokens"] == 1500
    assert rec["cost_known"] is True
    assert rec["estimated_cost_usd"] > 0


async def test_form_assistant_extract_review_approve_download(client, db):
    user = await register_user(client, email="formuser@example.com")
    headers = auth_headers(user["access_token"])

    # Seed an owned document with extracted data
    await db["documents"].insert_one(
        {
            "id": "11111111-1111-1111-1111-111111111111",
            "user_id": user["user"]["id"],
            "file_name": "income_cert.pdf",
            "document_type": "income_certificate",
            "extracted_data": {"annual_income": 120000, "state": "Andhra Pradesh", "page_number": 1},
        }
    )

    r_ext = await client.post(
        "/api/v1/forms/extract",
        headers=headers,
        data={"form_name": "Post-Matric Scholarship Form", "form_text": "Applicant full_name, annual_income, state, bank_account"},
    )
    assert r_ext.status_code == 201, r_ext.text
    form_id = r_ext.json()["id"]
    assert r_ext.json()["draft_payload"]["annual_income"] == 120000
    assert any(m["field_key"] == "bank_account" for m in r_ext.json()["missing_fields"])

    r_patch = await client.patch(
        f"/api/v1/forms/{form_id}",
        headers=headers,
        json={"draft_payload": {"bank_account": "SBIN0001234"}, "user_approved": True, "status": "approved"},
    )
    assert r_patch.status_code == 200
    assert r_patch.json()["user_approved"] is True

    r_dl = await client.get(f"/api/v1/forms/{form_id}/download", headers=headers)
    assert r_dl.status_code == 200
    assert "Post-Matric Scholarship Form" in r_dl.text


def test_form_assistant_discovers_unknown_fields_from_form_text():
    from app.api.v1.forms import _discover_dynamic_form_fields

    discovered = _discover_dynamic_form_fields(
        "Applicant Full Name: Satya\nFarm Survey Number: 8241\nCrop Insurance ID: ______"
    )
    by_key = {field["field_key"]: field for field in discovered}
    assert by_key["farm_survey_number"]["extracted_value"] == "8241"
    assert by_key["crop_insurance_id"]["extracted_value"] is None
    assert by_key["farm_survey_number"]["required"] is False
