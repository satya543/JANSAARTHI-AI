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

    repeated = await client.post(
        "/api/v1/forms/extract",
        headers=headers,
        data={"form_name": "Post-Matric Scholarship Form", "form_text": "Applicant full_name, annual_income, state, bank_account"},
    )
    assert repeated.status_code == 201, repeated.text
    assert [f["field_key"] for f in repeated.json()["identified_fields"]] == [
        f["field_key"] for f in r_ext.json()["identified_fields"]
    ]
    assert [f["field_key"] for f in repeated.json()["missing_fields"]] == [
        f["field_key"] for f in r_ext.json()["missing_fields"]
    ]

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


def test_form_assistant_field_inventory_is_stable_and_keeps_all_known_fields():
    from app.api.v1.forms import _identify_form_fields

    form_text = (
        "Applicant Full Name*: ______\n"
        "Annual Family Income (INR): ______\n"
        "State / Union Territory: ______\n"
        "Bank Account / IFSC Code: ______\n"
        "Farm Survey Number: ______"
    )
    first = _identify_form_fields(form_text)
    second = _identify_form_fields(form_text)
    first_keys = [field["field_key"] for field in first]
    assert first_keys == [field["field_key"] for field in second]
    assert first_keys[:4] == ["full_name", "annual_income", "state", "bank_account"]
    assert first_keys[-1] == "farm_survey_number"
    assert first[0]["required"] is True
    assert first[1]["required"] is False


async def test_repeated_identical_form_upload_reuses_the_same_extraction(client, monkeypatch):
    from app.api.v1 import forms

    user = await register_user(client, email="repeatform@example.com")
    headers = auth_headers(user["access_token"])
    calls = 0

    async def changeable_extractor(*_args, **_kwargs):
        nonlocal calls
        calls += 1
        return "Applicant Full Name*: ____\nAnnual Family Income: ____\nDistrict: ____"

    monkeypatch.setattr(forms, "_extract_text_from_upload", changeable_extractor)

    async def upload():
        return await client.post(
            "/api/v1/forms/extract",
            headers=headers,
            data={"form_name": "Scholarship application form"},
            files={"file": ("same-form.pdf", b"identical form bytes", "application/pdf")},
        )

    first = await upload()
    second = await upload()
    assert first.status_code == second.status_code == 201
    assert first.json()["id"] == second.json()["id"]
    assert first.json()["identified_fields"] == second.json()["identified_fields"]
    assert calls == 1


def test_form_assistant_matches_multilingual_labels_to_vault_fields():
    from app.api.v1.forms import _match_field_definition

    assert _match_field_definition("దరఖాస్తుదారు పేరు")["field_key"] == "full_name"
    assert _match_field_definition("जन्म तिथि")["field_key"] == "date_of_birth"
    assert _match_field_definition("పాన్ నంబర్")["field_key"] == "pan_number"
    assert _match_field_definition("स्थायी पता")["field_key"] == "address"
    assert _match_field_definition("Father Name")["field_key"] == "father_or_spouse_name"


async def test_form_assistant_uses_vault_values_when_form_text_is_unreadable(client, db, monkeypatch):
    from app.api.v1 import forms

    user = await register_user(client, email="formfallback@example.com")

    async def no_form_text(*_args, **_kwargs):
        return ""

    monkeypatch.setattr(forms, "_extract_text_from_upload", no_form_text)

    await db["documents"].insert_one({
        "id": "33333333-3333-3333-3333-333333333333",
        "user_id": user["user"]["id"],
        "file_name": "identity.pdf",
        "document_type": "aadhaar",
        "extracted_data": {"full_name": "Synthetic Applicant", "address": "Synthetic address"},
    })
    response = await client.post(
        "/api/v1/forms/extract",
        headers=auth_headers(user["access_token"]),
        data={"form_name": "Application"},
        files={"file": ("form.pdf", b"synthetic", "application/pdf")},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["draft_payload"]["full_name"] == "Synthetic Applicant"
    assert "could not be read" in body["analysis_notice"]


async def test_form_assistant_maps_sensitive_vault_fields_with_aadhaar_masking(client, db):
    user = await register_user(client, email="formvault@example.com")
    headers = auth_headers(user["access_token"])
    await db["documents"].insert_one({
        "id": "22222222-2222-2222-2222-222222222222",
        "user_id": user["user"]["id"],
        "file_name": "identity.pdf",
        "document_type": "aadhaar",
        "extracted_data": {
            "full_name": "Test Citizen",
            "aadhaar_number": "1234 5678 9012",
            "address": "Sample village, Andhra Pradesh",
            "gender": "Female",
            "pan_number": "ABCDE1234F",
        },
    })

    response = await client.post(
        "/api/v1/forms/extract",
        headers=headers,
        data={"form_name": "Identity Form", "form_text": "దరఖాస్తుదారు పేరు: ____\nఆధార్ నంబర్: ____\nపాన్ నంబర్: ____\nచిరునామా: ____\nలింగం: ____"},
    )
    assert response.status_code == 201, response.text
    payload = response.json()["draft_payload"]
    assert payload["full_name"] == "Test Citizen"
    assert payload["aadhaar_last4"] == "XXXX-XXXX-9012"
    assert payload["pan_number"] == "ABCDE1234F"
    assert payload["address"] == "Sample village, Andhra Pradesh"
    assert payload["gender"] == "Female"


def test_gemini_document_service_retries_transient_503(monkeypatch):
    from app.services.gemini_document_service import GeminiDocumentService

    class ServiceUnavailable(Exception):
        status_code = 503

    class Models:
        attempts = 0

        def generate_content(self, **kwargs):
            self.attempts += 1
            if self.attempts == 1:
                raise ServiceUnavailable("temporary upstream outage")
            return type("Response", (), {"text": '{"ok": true}'})()

    class Client:
        models = Models()

    service = GeminiDocumentService(Settings(_env_file=None, gemini_api_key="test"))
    service._client = Client()
    monkeypatch.setattr("app.services.gemini_document_service.time.sleep", lambda _seconds: None)

    assert service._generate_json("test") == {"ok": True}
    assert service._client.models.attempts == 2


def test_gemini_aadhaar_fields_are_normalized_for_vault_mapping():
    from app.services.gemini_document_service import _canonical_document_fields

    fields = _canonical_document_fields(
        "aadhaar",
        {"Name": "Synthetic Applicant", "Aadhaar Number": "0000 1111 2222", "Address": "Synthetic address", "DOB": "01/01/2000", "Gender": "Female"},
    )
    assert fields["full_name"] == "Synthetic Applicant"
    assert fields["aadhaar_number"] == "0000 1111 2222"
    assert fields["address"] == "Synthetic address"
    assert fields["date_of_birth"] == "01/01/2000"
    assert fields["gender"] == "Female"


def test_gemini_land_and_school_fields_are_normalized_for_vault_mapping():
    from app.services.gemini_document_service import _canonical_document_fields

    land = _canonical_document_fields(
        "land_record",
        {"Survey Number": "SYN-14", "Land Area": "1.25 acres", "District": "Guntur"},
    )
    school = _canonical_document_fields(
        "marksheet",
        {"Student Name": "Synthetic Student", "Hall Ticket Number": "SYN-2026", "Percentage": 82.5},
    )
    assert land["survey_number"] == "SYN-14"
    assert land["land_area"] == "1.25 acres"
    assert land["district"] == "Guntur"
    assert school["full_name"] == "Synthetic Student"
    assert school["roll_number"] == "SYN-2026"
    assert school["percentage"] == 82.5


def test_gemini_response_parser_reads_candidate_parts_and_json_fences():
    from app.services.gemini_document_service import GeminiDocumentService

    response = type("Response", (), {
        "text": "",
        "parsed": None,
        "candidates": [type("Candidate", (), {
            "content": type("Content", (), {
                "parts": [type("Part", (), {"text": '```json\n{"fields":[{"label":"Applicant Name"}]}\n```'})()],
            })(),
        })()],
    })()
    assert GeminiDocumentService._response_json(response) == {"fields": [{"label": "Applicant Name"}]}


def test_gemini_response_parser_unwraps_json_encoded_as_a_string():
    from app.services.gemini_document_service import GeminiDocumentService

    response = type("Response", (), {"text": '"{\\"form_title\\":\\"Test Form\\",\\"fields\\":[]}"', "parsed": None, "candidates": []})()
    assert GeminiDocumentService._response_json(response) == {"form_title": "Test Form", "fields": []}


async def test_gemini_form_retries_plain_text_when_json_response_is_unreadable(monkeypatch):
    from app.core.exceptions import AIServiceError
    from app.services.gemini_document_service import GeminiDocumentService

    service = GeminiDocumentService(Settings(_env_file=None, gemini_api_key="test"))

    def invalid_json(*_args, **_kwargs):
        raise AIServiceError("unreadable", "gemini_invalid_response", status_code=502)

    monkeypatch.setattr(service, "_generate_json", invalid_json)
    monkeypatch.setattr(service, "_generate_form_text", lambda *_args, **_kwargs: "Applicant Name: \nAnnual Income: ")
    result = await service.analyze_form(b"synthetic image", "image/png", "", "en")
    assert result["text"] == "Applicant Name: \nAnnual Income: "
