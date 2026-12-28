"""Scheme catalogue endpoint tests."""

from __future__ import annotations

from uuid import uuid4

from tests.helpers import register_and_headers


async def _first_scheme_ids(db):
    docs = await db["schemes"].find({}).to_list(length=10)
    return [str(doc["id"]) for doc in docs]


async def test_list_search_filter_and_pagination(client, seeded_db):
    _, headers = await register_and_headers(client, email="schemes@example.com")

    listing = await client.get("/api/v1/schemes/?page=1&page_size=2", headers=headers)
    assert listing.status_code == 200
    page = listing.json()
    assert page["total"] == 6
    assert page["pages"] == 3
    assert page["page_size"] == 2
    assert len(page["items"]) == 2
    names = [item["name"] for item in page["items"]]
    assert names == sorted(names)

    second = await client.get("/api/v1/schemes/?page=2&page_size=2", headers=headers)
    assert len(second.json()["items"]) == 2
    assert {i["id"] for i in page["items"]}.isdisjoint({i["id"] for i in second.json()["items"]})

    search = await client.get("/api/v1/schemes/?search=farmer", headers=headers)
    assert search.status_code == 200
    assert search.json()["total"] >= 1
    assert any("PM-KISAN" in item["name"] for item in search.json()["items"])

    category = await client.get("/api/v1/schemes/?category=health", headers=headers)
    assert category.status_code == 200
    assert category.json()["total"] == 1
    assert category.json()["items"][0]["slug"] == "ayushman-bharat-pmjay"

    state = await client.get("/api/v1/schemes/?state=Telangana", headers=headers)
    assert state.status_code == 200
    assert state.json()["total"] == 6

    regex_safe = await client.get("/api/v1/schemes/?search=.*", headers=headers)
    assert regex_safe.status_code == 200
    assert regex_safe.json()["total"] == 0


async def test_get_scheme_by_id_and_slug(client, seeded_db):
    _, headers = await register_and_headers(client, email="schemeget@example.com")
    ids = await _first_scheme_ids(seeded_db)

    by_id = await client.get(f"/api/v1/schemes/{ids[0]}", headers=headers)
    assert by_id.status_code == 200
    assert by_id.json()["id"] == ids[0]
    assert "eligibility_criteria" in by_id.json()

    by_slug = await client.get("/api/v1/schemes/pm-kisan", headers=headers)
    assert by_slug.status_code == 200
    assert by_slug.json()["slug"] == "pm-kisan"
    assert by_slug.json()["state"] == "central"

    missing = await client.get(f"/api/v1/schemes/{uuid4()}", headers=headers)
    assert missing.status_code == 404
    assert missing.json()["error_code"] == "scheme_not_found"

    sources = await client.get("/api/v1/schemes/pm-kisan/sources", headers=headers)
    assert sources.status_code == 200
    assert sources.json()["official_url"] == "https://pmkisan.gov.in"

    bad_slug = await client.get("/api/v1/schemes/does-not-exist", headers=headers)
    assert bad_slug.status_code == 404


async def test_compare_schemes(client, seeded_db):
    _, headers = await register_and_headers(client, email="compare@example.com")
    ids = await _first_scheme_ids(seeded_db)

    repeated = await client.get(
        "/api/v1/schemes/compare",
        headers=headers,
        params=[("ids", ids[0]), ("ids", ids[1])],
    )
    assert repeated.status_code == 200, repeated.text
    assert repeated.json()["count"] == 2
    assert [s["id"] for s in repeated.json()["schemes"]] == [ids[0], ids[1]]

    comma = await client.get(
        f"/api/v1/schemes/compare?ids={ids[0]},{ids[2]}", headers=headers
    )
    assert comma.status_code == 200
    assert comma.json()["count"] == 2

    slugs = await client.get(
        "/api/v1/schemes/compare?ids=pm-kisan,ayushman-bharat-pmjay", headers=headers
    )
    assert slugs.status_code == 200
    assert slugs.json()["schemes"][0]["slug"] == "pm-kisan"

    one = await client.get(f"/api/v1/schemes/compare?ids={ids[0]}", headers=headers)
    assert one.status_code == 400
    assert one.json()["error_code"] == "invalid_compare_request"

    duplicate_only = await client.get(
        f"/api/v1/schemes/compare?ids={ids[0]},{ids[0]}", headers=headers
    )
    assert duplicate_only.status_code == 400

    too_many = await client.get(
        "/api/v1/schemes/compare", headers=headers, params=[("ids", i) for i in ids[:6]]
    )
    assert too_many.status_code == 400
    assert too_many.json()["error_code"] == "invalid_compare_request"

    missing = await client.get(
        f"/api/v1/schemes/compare?ids={ids[0]},missing-slug", headers=headers
    )
    assert missing.status_code == 404
    assert missing.json()["error_code"] == "scheme_not_found"

    no_ids = await client.get("/api/v1/schemes/compare", headers=headers)
    assert no_ids.status_code == 422


async def test_schemes_require_auth(client, seeded_db):
    # Public catalogue and detail endpoints back the public discovery pages.
    listing = await client.get("/api/v1/schemes/")
    assert listing.status_code == 200
    assert listing.json()["total"] == 6
    first = listing.json()["items"][0]
    detail = await client.get(f"/api/v1/schemes/{first['slug']}")
    assert detail.status_code == 200
    assert detail.json()["id"] == first["id"]
    compare = await client.get("/api/v1/schemes/compare?ids=pm-kisan,ayushman-bharat-pmjay")
    assert compare.status_code == 200
    sources = await client.get("/api/v1/schemes/pm-kisan/sources")
    assert sources.status_code == 200


def test_scheme_schema_maps_live_eligibility_rules_column():
    from app.schemas.scheme import SchemeOut

    scheme = SchemeOut.model_validate({
        "id": "11111111-1111-4111-8111-111111111101",
        "slug": "sample-scholarship",
        "name": "Sample scholarship",
        "eligibility_rules": {"max_annual_income": 250000, "categories": ["SC"]},
    })
    assert scheme.eligibility_criteria.max_annual_income == 250000
    assert scheme.eligibility_criteria.categories == ["SC"]
