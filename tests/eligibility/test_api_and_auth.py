"""API integration, authentication, and RBAC access control tests."""

from __future__ import annotations


def _auth_headers(user_id: str, role: str = "citizen") -> dict[str, str]:
    return {
        "Authorization": "Bearer test-synthetic-token",
        "X-User-Id": user_id,
        "X-User-Role": role,
    }


def test_health_and_public_scheme_endpoints(api_client):
    health = api_client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    schemes_resp = api_client.get("/api/v1/schemes")
    assert schemes_resp.status_code == 200
    scheme_ids = {s["scheme_id"] for s in schemes_resp.json()}
    assert "pm-kisan" in scheme_ids

    missing_resp = api_client.get("/api/v1/schemes/does-not-exist")
    assert missing_resp.status_code == 404


def test_auth_required_on_protected_endpoints(api_client, eligible_farmer_profile):
    payload = {
        "scheme_id": "pm-kisan",
        "profile": eligible_farmer_profile.model_dump(mode="json"),
    }
    resp = api_client.post("/api/v1/eligibility/assess", json=payload)
    assert resp.status_code == 401

    resp_bad_scheme = api_client.post(
        "/api/v1/eligibility/assess",
        json=payload,
        headers={"Authorization": "Basic abc"},
    )
    assert resp_bad_scheme.status_code == 401


def test_citizen_cannot_access_another_users_profile(api_client, eligible_farmer_profile):
    payload = {
        "scheme_id": "pm-kisan",
        "profile": eligible_farmer_profile.model_dump(mode="json"),
    }
    resp = api_client.post(
        "/api/v1/eligibility/assess",
        json=payload,
        headers=_auth_headers("other-citizen-999", role="citizen"),
    )
    assert resp.status_code == 403

    # Reviewer/admin role is allowed
    reviewer_resp = api_client.post(
        "/api/v1/eligibility/assess",
        json=payload,
        headers=_auth_headers("reviewer-001", role="reviewer"),
    )
    assert reviewer_resp.status_code == 200
    assert reviewer_resp.json()["status"] == "eligible"


def test_end_to_end_api_flow_and_metrics_recorded(
    api_client,
    eligible_farmer_profile,
    farmer_documents,
):
    headers = _auth_headers(eligible_farmer_profile.user_id)
    profile_json = eligible_farmer_profile.model_dump(mode="json")
    docs_json = [d.model_dump(mode="json") for d in farmer_documents]

    assess = api_client.post(
        "/api/v1/eligibility/assess",
        json={"scheme_id": "pm-kisan", "profile": profile_json},
        headers=headers,
    )
    assert assess.status_code == 200
    assert assess.json()["evaluation_mode"] == "deterministic_rule"

    batch = api_client.post(
        "/api/v1/eligibility/assess-batch",
        json={"profile": profile_json, "scheme_ids": ["pm-kisan", "ap-annadata-state-support"]},
        headers=headers,
    )
    assert batch.status_code == 200
    assert len(batch.json()) == 2

    compare = api_client.post(
        "/api/v1/schemes/compare",
        json={
            "scheme_ids": ["pm-kisan", "nsp-post-matric-scholarship"],
            "profile": profile_json,
        },
        headers=headers,
    )
    assert compare.status_code == 200
    assert "nsp-post-matric-scholarship" in compare.json()["flagged_conflicts"]

    checklist = api_client.post(
        "/api/v1/checklists/generate",
        json={"scheme_id": "pm-kisan", "profile": profile_json, "documents": docs_json},
        headers=headers,
    )
    assert checklist.status_code == 200
    assert checklist.json()["satisfied_mandatory_count"] == 3

    readiness = api_client.post(
        "/api/v1/applications/readiness",
        json={"scheme_id": "pm-kisan", "profile": profile_json, "documents": docs_json},
        headers=headers,
    )
    assert readiness.status_code == 200
    assert readiness.json()["is_approval_probability"] is False

    validation = api_client.post(
        "/api/v1/applications/validate",
        json={"scheme_id": "pm-kisan", "profile": profile_json, "documents": docs_json},
        headers=headers,
    )
    assert validation.status_code == 200
    assert validation.json()["auto_submitted"] is False

    metrics_resp = api_client.get("/metrics")
    assert metrics_resp.status_code == 200
    body = metrics_resp.text
    assert "jansaarthi_api_requests_total" in body
    assert "jansaarthi_api_request_duration_seconds" in body
    assert "jansaarthi_eligibility_assessments_total" in body
