"""Frontend/backend contract compatibility tests.

Ensures JSON payloads consumed by 24501A0580 (React/Vite frontend) contain
all documented keys, are strictly JSON-serializable, and carry required disclaimers.
"""

from __future__ import annotations

import json


def _headers(user_id: str) -> dict[str, str]:
    return {"Authorization": "Bearer contract-token", "X-User-Id": user_id}


def test_eligibility_response_contract(api_client, eligible_farmer_profile):
    resp = api_client.post(
        "/api/v1/eligibility/assess",
        json={
            "scheme_id": "pm-kisan",
            "profile": eligible_farmer_profile.model_dump(mode="json"),
        },
        headers=_headers(eligible_farmer_profile.user_id),
    )
    assert resp.status_code == 200
    data = json.loads(resp.text)
    required_keys = {
        "assessment_id",
        "user_id",
        "scheme_id",
        "scheme_name",
        "status",
        "summary",
        "evaluation_mode",
        "satisfied_conditions",
        "unsatisfied_conditions",
        "missing_information",
        "review_conditions",
        "validation_issues",
        "evidence_references",
        "disclaimer",
        "assessed_at",
        "schema_version",
    }
    assert required_keys.issubset(data.keys())


def test_checklist_and_readiness_response_contract(
    api_client,
    eligible_farmer_profile,
    farmer_documents,
):
    headers = _headers(eligible_farmer_profile.user_id)
    body = {
        "scheme_id": "pm-kisan",
        "profile": eligible_farmer_profile.model_dump(mode="json"),
        "documents": [d.model_dump(mode="json") for d in farmer_documents],
    }

    chk = api_client.post("/api/v1/checklists/generate", json=body, headers=headers).json()
    for key in (
        "checklist_id",
        "mandatory_documents",
        "optional_documents",
        "available_documents",
        "missing_documents",
        "documents_requiring_review",
        "export",
        "disclaimer",
    ):
        assert key in chk
    for export_key in ("filename_base", "markdown", "csv_content", "json_payload"):
        assert export_key in chk["export"]

    rdy = api_client.post("/api/v1/applications/readiness", json=body, headers=headers).json()
    for key in (
        "readiness_id",
        "preparation_percentage",
        "readiness_band",
        "is_approval_probability",
        "calculation_explanation",
        "component_breakdown",
        "missing_fields",
        "missing_mandatory_documents",
        "remaining_steps",
        "disclaimer",
    ):
        assert key in rdy
    assert rdy["is_approval_probability"] is False
    assert isinstance(rdy["preparation_percentage"], (int, float))
