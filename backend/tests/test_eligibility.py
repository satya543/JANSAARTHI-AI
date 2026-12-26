"""Eligibility assessment endpoint tests."""

from __future__ import annotations

from tests.helpers import complete_profile, register_and_headers


async def _scheme(db, slug: str) -> dict:
    doc = await db["schemes"].find_one({"slug": slug})
    assert doc is not None, f"missing seed scheme {slug}"
    return doc


async def test_assess_single_scheme_eligible(client, seeded_db, db):
    data, headers = await register_and_headers(client, email="elig@example.com")
    await complete_profile(client, headers)  # farmer, income 150000, age ~30

    pm_kisan = await _scheme(db, "pm-kisan")
    response = await client.post(
        "/api/v1/eligibility/assess",
        headers=headers,
        json={"scheme_id": "pm-kisan"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total"] == 1
    assert body["eligible_count"] == 1
    assessment = body["assessments"][0]
    assert assessment["scheme_id"] == str(pm_kisan["id"])
    assert assessment["scheme_slug"] == "pm-kisan"
    assert assessment["status"] == "eligible"
    assert assessment["eligible"] is True
    assert assessment["score"] == 100.0
    assert len(assessment["matched_criteria"]) == 3
    assert assessment["unmet_criteria"] == []
    assert assessment["missing_information"] == []
    assert assessment["user_id"] == data["user"]["id"]

    stored = await db["eligibility_assessments"].find_one(
        {"id": assessment["id"]}
    )
    assert stored is not None
    assert stored["input_profile"]["annual_income"] == 150000
    assert stored["matched_schemes"][0]["scheme_id"] == pm_kisan["id"]

    # Retrieve single assessment endpoint
    fetched = await client.get(f"/api/v1/eligibility/{assessment['id']}", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["id"] == assessment["id"]


async def test_assess_not_eligible_due_to_income(client, seeded_db):
    _, headers = await register_and_headers(client, email="notelig@example.com")
    await complete_profile(client, headers, occupation="farmer", annual_income=500000)

    response = await client.post(
        "/api/v1/eligibility/assess",
        headers=headers,
        json={"scheme_id": "ayushman-bharat-pmjay"},
    )
    assert response.status_code == 200
    assessment = response.json()["assessments"][0]
    assert assessment["status"] == "not_eligible"
    assert assessment["eligible"] is False
    assert assessment["score"] < 100
    assert any("income" in reason.lower() for reason in assessment["unmet_criteria"])
    assert response.json()["eligible_count"] == 0


async def test_assess_needs_more_info_without_profile(client, seeded_db):
    _, headers = await register_and_headers(client, email="incomplete@example.com")
    response = await client.post(
        "/api/v1/eligibility/assess",
        headers=headers,
        json={"scheme_id": "atal-pension-yojana"},
    )
    assert response.status_code == 200
    assessment = response.json()["assessments"][0]
    assert assessment["status"] == "needs_more_info"
    assert assessment["eligible"] is False
    assert "date_of_birth" in assessment["missing_information"]
    assert assessment["unmet_criteria"] == []


async def test_assess_all_schemes_and_history(client, seeded_db, db):
    _, headers = await register_and_headers(client, email="all-schemes@example.com")
    await complete_profile(client, headers)

    response = await client.post(
        "/api/v1/eligibility/assess", headers=headers, json={}
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total"] == 6
    assert len(body["assessments"]) == 6
    assert body["eligible_count"] == sum(1 for a in body["assessments"] if a["eligible"])
    # The farmer profile should be eligible for PM-KISAN.
    by_slug = {a["scheme_slug"]: a for a in body["assessments"]}
    assert by_slug["pm-kisan"]["eligible"] is True

    history = await client.get("/api/v1/eligibility/history", headers=headers)
    assert history.status_code == 200
    page = history.json()
    assert page["total"] == 6
    assert page["page"] == 1 and page["pages"] == 1
    assert len(page["items"]) == 6

    pm_kisan = await _scheme(db, "pm-kisan")
    filtered = await client.get(
        f"/api/v1/eligibility/history?scheme_id={pm_kisan['id']}", headers=headers
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["scheme_slug"] == "pm-kisan"

    paged = await client.get(
        "/api/v1/eligibility/history?page=1&page_size=2", headers=headers
    )
    assert paged.json()["total"] == 6
    assert paged.json()["pages"] == 3
    assert len(paged.json()["items"]) == 2

    invalid_filter = await client.get(
        "/api/v1/eligibility/history?scheme_id=not-an-id", headers=headers
    )
    assert invalid_filter.status_code == 400


async def test_profile_override_and_validation(client, seeded_db):
    _, headers = await register_and_headers(client, email="override@example.com")
    response = await client.post(
        "/api/v1/eligibility/assess",
        headers=headers,
        json={
            "scheme_id": "pm-kisan",
            "profile_override": {
                "date_of_birth": "1985-01-01",
                "occupation": "farmer",
                "is_farmer": True,
                "state": "Telangana",
            },
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["assessments"][0]["eligible"] is True

    future_dob = await client.post(
        "/api/v1/eligibility/assess",
        headers=headers,
        json={
            "scheme_id": "pm-kisan",
            "profile_override": {"date_of_birth": "2999-01-01"},
        },
    )
    assert future_dob.status_code == 422

    unknown_field = await client.post(
        "/api/v1/eligibility/assess",
        headers=headers,
        json={"profile_override": {"aadhaar": "1234"}},
    )
    assert unknown_field.status_code == 422


async def test_assess_unknown_scheme(client, seeded_db):
    _, headers = await register_and_headers(client, email="noscheme@example.com")
    missing = await client.post(
        "/api/v1/eligibility/assess",
        headers=headers,
        json={"scheme_id": "unknown-scheme"},
    )
    assert missing.status_code == 404
    assert missing.json()["error_code"] == "scheme_not_found"


async def test_eligibility_requires_auth_and_is_user_scoped(client, seeded_db):
    assert (await client.post("/api/v1/eligibility/assess", json={})).status_code == 401
    assert (await client.get("/api/v1/eligibility/history")).status_code == 401

    data_a, headers_a = await register_and_headers(client, email="elig-a@example.com")
    _, headers_b = await register_and_headers(client, email="elig-b@example.com")
    await client.post("/api/v1/eligibility/assess", headers=headers_a, json={})
    history_b = await client.get("/api/v1/eligibility/history", headers=headers_b)
    assert history_b.json()["total"] == 0
    assert data_a["user"]["id"]
