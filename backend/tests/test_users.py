"""User profile endpoint tests."""

from __future__ import annotations

from tests.helpers import auth_headers, register_user


async def test_get_and_update_profile(client):
    data = await register_user(client, email="profile@example.com")
    headers = auth_headers(data["access_token"])

    initial = await client.get("/api/v1/users/me", headers=headers)
    assert initial.status_code == 200
    assert initial.json()["annual_income"] is None
    assert initial.json()["full_name"] == "Test Citizen"

    update = await client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={
            "full_name": "Updated Name",
            "date_of_birth": "1995-05-15",
            "gender": "female",
            "state": "Telangana",
            "category": "obc",
            "annual_income": 150000,
            "occupation": "farmer",
            "is_student": False,
            "is_farmer": True,
            "disability_percentage": 10,
        },
    )
    assert update.status_code == 200, update.text
    body = update.json()
    assert body["full_name"] == "Updated Name"
    assert body["date_of_birth"] == "1995-05-15"
    assert body["gender"] == "female"
    assert body["category"] == "obc"
    assert body["annual_income"] == 150000
    assert body["is_farmer"] is True
    assert body["disability_percentage"] == 10

    fetched = await client.get("/api/v1/users/me", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["state"] == "Telangana"
    assert "password_hash" not in fetched.json()

    # Partial update preserves other fields and can clear with null.
    partial = await client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"annual_income": None},
    )
    assert partial.status_code == 200
    assert partial.json()["annual_income"] is None
    assert partial.json()["full_name"] == "Updated Name"


async def test_empty_profile_update_rejected(client):
    data = await register_user(client, email="emptyprofile@example.com")
    response = await client.patch(
        "/api/v1/users/me", headers=auth_headers(data["access_token"]), json={}
    )
    assert response.status_code == 400
    assert response.json()["error_code"] == "empty_update"


async def test_profile_validation_errors(client):
    data = await register_user(client, email="badprofile@example.com")
    headers = auth_headers(data["access_token"])

    invalid_category = await client.patch(
        "/api/v1/users/me", headers=headers, json={"category": "invalid"}
    )
    assert invalid_category.status_code == 422

    future_dob = await client.patch(
        "/api/v1/users/me", headers=headers, json={"date_of_birth": "2999-01-01"}
    )
    assert future_dob.status_code == 422

    negative_income = await client.patch(
        "/api/v1/users/me", headers=headers, json={"annual_income": -1}
    )
    assert negative_income.status_code == 422

    fractional_income = await client.patch(
        "/api/v1/users/me", headers=headers, json={"annual_income": 150000.5}
    )
    assert fractional_income.status_code == 422

    bad_disability = await client.patch(
        "/api/v1/users/me", headers=headers, json={"disability_percentage": 150}
    )
    assert bad_disability.status_code == 422

    trying_privilege_escalation = await client.patch(
        "/api/v1/users/me", headers=headers, json={"role": "admin"}
    )
    assert trying_privilege_escalation.status_code == 422


async def test_profile_requires_authentication(client):
    assert (await client.get("/api/v1/users/me")).status_code == 401
    assert (await client.patch("/api/v1/users/me", json={"full_name": "X Y"})).status_code == 401
