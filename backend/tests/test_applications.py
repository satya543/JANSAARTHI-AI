"""Application CRUD, ownership, workflow and history tests."""

from __future__ import annotations

from bson import ObjectId

from tests.helpers import (
    auth_headers,
    register_and_headers,
    upload_document,
)


async def _create_application(client, headers, scheme_id="pm-kisan", **extra):
    payload = {
        "scheme_id": scheme_id,
        "form_data": {"bank_account": "XXXX1234", "aadhaar_last4": "5678"},
        "notes": "My PM-KISAN application",
    }
    payload.update(extra)
    response = await client.post("/api/v1/applications/", headers=headers, json=payload)
    return response


async def test_create_list_get_application(client, seeded_db, db):
    data, headers = await register_and_headers(client, email="app@example.com")
    doc = await upload_document(client, headers)
    response = await _create_application(client, headers, documents=[doc["id"]])
    assert response.status_code == 201, response.text
    app = response.json()
    assert app["application_number"].startswith("APP-")
    assert app["status"] == "draft"
    assert app["user_id"] == data["user"]["id"]
    assert app["scheme_name"].startswith("Pradhan Mantri Kisan")
    assert app["documents"] == [doc["id"]]
    assert app["form_data"]["bank_account"] == "XXXX1234"
    assert app["notes"] == "My PM-KISAN application"
    assert app["submitted_at"] is None
    assert len(app["id"]) == 24

    listing = await client.get("/api/v1/applications/", headers=headers)
    assert listing.status_code == 200
    page = listing.json()
    assert page["total"] == 1
    assert page["items"][0]["id"] == app["id"]

    submitted_filter = await client.get(
        "/api/v1/applications/?status=submitted", headers=headers
    )
    assert submitted_filter.json()["total"] == 0
    invalid_filter = await client.get(
        "/api/v1/applications/?status=bogus", headers=headers
    )
    assert invalid_filter.status_code == 422

    fetched = await client.get(f"/api/v1/applications/{app['id']}", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["id"] == app["id"]

    history = await client.get(
        f"/api/v1/applications/{app['id']}/history", headers=headers
    )
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["action"] == "created"
    assert history.json()[0]["to_status"] == "draft"

    # A notification is created for the draft.
    notifications = await db["notifications"].find({"user_id": ObjectId(data["user"]["id"])}).to_list(10)
    assert len(notifications) == 1
    assert notifications[0]["category"] == "application"


async def test_create_application_validation(client, seeded_db):
    _, headers = await register_and_headers(client, email="appval@example.com")
    _, other_headers = await register_and_headers(client, email="appother@example.com")
    other_doc = await upload_document(client, other_headers)

    missing_scheme = await _create_application(client, headers, scheme_id="no-such-scheme")
    assert missing_scheme.status_code == 404
    assert missing_scheme.json()["error_code"] == "scheme_not_found"

    foreign_doc = await _create_application(client, headers, documents=[other_doc["id"]])
    assert foreign_doc.status_code == 400
    assert foreign_doc.json()["error_code"] == "invalid_document_reference"

    invalid_doc = await _create_application(client, headers, documents=["not-an-id"])
    assert invalid_doc.status_code == 400
    assert invalid_doc.json()["error_code"] == "invalid_object_id"

    unknown_field = await client.post(
        "/api/v1/applications/",
        headers=headers,
        json={"scheme_id": "pm-kisan", "status": "approved"},
    )
    assert unknown_field.status_code == 422


async def test_edit_draft_and_submit_flow(client, seeded_db):
    _, headers = await register_and_headers(client, email="flow@example.com")
    app = (await _create_application(client, headers)).json()
    app_id = app["id"]

    patched = await client.patch(
        f"/api/v1/applications/{app_id}",
        headers=headers,
        json={"notes": "Updated notes", "form_data": {"k": "v"}},
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["notes"] == "Updated notes"
    assert patched.json()["form_data"] == {"k": "v"}

    empty_patch = await client.patch(
        f"/api/v1/applications/{app_id}", headers=headers, json={}
    )
    assert empty_patch.status_code == 400
    assert empty_patch.json()["error_code"] == "empty_update"

    submitted = await client.patch(
        f"/api/v1/applications/{app_id}", headers=headers, json={"status": "submitted"}
    )
    assert submitted.status_code == 200, submitted.text
    assert submitted.json()["status"] == "submitted"
    assert submitted.json()["submitted_at"] is not None

    # Editing after submission is not allowed for citizens.
    locked = await client.patch(
        f"/api/v1/applications/{app_id}", headers=headers, json={"notes": "late"}
    )
    assert locked.status_code == 409
    assert locked.json()["error_code"] == "application_not_editable"

    # Citizen cannot set admin-only statuses.
    forbidden = await client.patch(
        f"/api/v1/applications/{app_id}",
        headers=headers,
        json={"status": "under_review"},
    )
    assert forbidden.status_code == 403
    assert forbidden.json()["error_code"] == "status_transition_forbidden"

    invalid_next = await client.patch(
        f"/api/v1/applications/{app_id}", headers=headers, json={"status": "approved"}
    )
    assert invalid_next.status_code == 409
    assert invalid_next.json()["error_code"] == "invalid_status_transition"

    withdraw = await client.patch(
        f"/api/v1/applications/{app_id}", headers=headers, json={"status": "withdrawn"}
    )
    assert withdraw.status_code == 200
    assert withdraw.json()["status"] == "withdrawn"

    closed = await client.patch(
        f"/api/v1/applications/{app_id}", headers=headers, json={"notes": "after close"}
    )
    assert closed.status_code == 409
    assert closed.json()["error_code"] == "application_closed"

    terminal = await client.patch(
        f"/api/v1/applications/{app_id}", headers=headers, json={"status": "submitted"}
    )
    assert terminal.status_code == 409
    assert terminal.json()["error_code"] == "invalid_status_transition"

    history = await client.get(
        f"/api/v1/applications/{app_id}/history", headers=headers
    )
    actions = [entry["action"] for entry in history.json()]
    assert actions == ["created", "updated", "status_changed", "status_changed"]
    assert history.json()[2]["from_status"] == "draft"
    assert history.json()[2]["to_status"] == "submitted"


async def test_admin_review_and_documents_required_flow(client, seeded_db, db):
    data, headers = await register_and_headers(client, email="adminflow@example.com")
    app = (await _create_application(client, headers)).json()
    app_id = app["id"]
    await client.patch(
        f"/api/v1/applications/{app_id}", headers=headers, json={"status": "submitted"}
    )

    # Promote the user to admin in the database and re-login for clarity.
    await db["users"].update_one(
        {"_id": ObjectId(data["user"]["id"])}, {"$set": {"role": "admin"}}
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "adminflow@example.com", "password": "StrongPass123"},
    )
    admin_headers = auth_headers(login.json()["access_token"])

    reviewing = await client.patch(
        f"/api/v1/applications/{app_id}",
        headers=admin_headers,
        json={"status": "under_review"},
    )
    assert reviewing.status_code == 200
    assert reviewing.json()["status"] == "under_review"

    needs_docs = await client.patch(
        f"/api/v1/applications/{app_id}",
        headers=admin_headers,
        json={"status": "documents_required", "notes": "Upload bank passbook"},
    )
    assert needs_docs.status_code == 200
    assert needs_docs.json()["status"] == "documents_required"
    assert needs_docs.json()["notes"] == "Upload bank passbook"

    # Citizen can edit and resubmit while documents are requested.
    doc = await upload_document(
        client, headers, filename="passbook.pdf", document_type="bank_passbook"
    )
    updated = await client.patch(
        f"/api/v1/applications/{app_id}",
        headers=headers,
        json={"documents": [doc["id"]], "status": "submitted"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["status"] == "submitted"
    assert updated.json()["documents"] == [doc["id"]]

    await client.patch(
        f"/api/v1/applications/{app_id}",
        headers=admin_headers,
        json={"status": "under_review"},
    )
    approved = await client.patch(
        f"/api/v1/applications/{app_id}",
        headers=admin_headers,
        json={"status": "approved"},
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    # Approved is terminal even for admins.
    reopened = await client.patch(
        f"/api/v1/applications/{app_id}",
        headers=admin_headers,
        json={"status": "under_review"},
    )
    assert reopened.status_code == 409

    notifications = await client.get("/api/v1/notifications/", headers=headers)
    statuses = [n["category"] for n in notifications.json()["items"]]
    assert statuses and all(cat == "application" for cat in statuses)
    assert notifications.json()["total"] >= 3


async def test_application_ownership_isolation(client, seeded_db):
    _, headers_a = await register_and_headers(client, email="appowner@example.com")
    _, headers_b = await register_and_headers(client, email="appintruder@example.com")
    app = (await _create_application(client, headers_a)).json()

    assert (
        await client.get(f"/api/v1/applications/{app['id']}", headers=headers_b)
    ).status_code == 404
    assert (
        await client.get(f"/api/v1/applications/{app['id']}/history", headers=headers_b)
    ).status_code == 404
    assert (
        await client.patch(
            f"/api/v1/applications/{app['id']}",
            headers=headers_b,
            json={"notes": "hijack"},
        )
    ).status_code == 404
    list_b = await client.get("/api/v1/applications/", headers=headers_b)
    assert list_b.json()["total"] == 0

    invalid = await client.get("/api/v1/applications/not-an-id", headers=headers_a)
    assert invalid.status_code == 400


async def test_application_endpoints_require_auth(client, seeded_db):
    assert (await client.get("/api/v1/applications/")).status_code == 401
    assert (
        await client.post("/api/v1/applications/", json={"scheme_id": "pm-kisan"})
    ).status_code == 401
