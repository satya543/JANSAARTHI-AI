"""Notification endpoint tests."""

from __future__ import annotations

from tests.helpers import register_and_headers


async def test_notifications_lifecycle(client, seeded_db):
    _, headers = await register_and_headers(client, email="notif@example.com")

    empty = await client.get("/api/v1/notifications/", headers=headers)
    assert empty.status_code == 200
    assert empty.json()["total"] == 0

    created = await client.post(
        "/api/v1/applications/", headers=headers, json={"scheme_id": "pm-kisan"}
    )
    app_id = created.json()["id"]
    await client.patch(
        f"/api/v1/applications/{app_id}",
        headers=headers,
        json={"status": "submitted"},
    )

    listing = await client.get("/api/v1/notifications/", headers=headers)
    assert listing.status_code == 200
    page = listing.json()
    assert page["total"] == 2
    assert page["items"][0]["title"] == "Application status updated"
    assert page["items"][0]["read"] is False
    assert page["items"][0]["related_entity_type"] == "application"
    assert page["items"][0]["related_entity_id"] == app_id
    assert page["items"][1]["title"] == "Application draft created"

    count = await client.get("/api/v1/notifications/unread-count", headers=headers)
    assert count.json()["unread"] == 2

    unread = await client.get("/api/v1/notifications/?unread_only=true", headers=headers)
    assert unread.json()["total"] == 2

    first_id = page["items"][0]["id"]
    marked = await client.patch(
        f"/api/v1/notifications/{first_id}/read", headers=headers
    )
    assert marked.status_code == 200
    assert marked.json()["read"] is True
    assert marked.json()["read_at"] is not None

    # Idempotent.
    again = await client.patch(
        f"/api/v1/notifications/{first_id}/read", headers=headers
    )
    assert again.status_code == 200
    assert again.json()["read"] is True

    assert (
        await client.get("/api/v1/notifications/unread-count", headers=headers)
    ).json()["unread"] == 1
    unread_after = await client.get(
        "/api/v1/notifications/?unread_only=true", headers=headers
    )
    assert unread_after.json()["total"] == 1

    read_all = await client.post("/api/v1/notifications/read-all", headers=headers)
    assert read_all.status_code == 200
    assert read_all.json()["updated"] == 1
    assert (
        await client.get("/api/v1/notifications/unread-count", headers=headers)
    ).json()["unread"] == 0

    paged = await client.get(
        "/api/v1/notifications/?page=1&page_size=1", headers=headers
    )
    assert paged.json()["total"] == 2
    assert paged.json()["pages"] == 2
    assert len(paged.json()["items"]) == 1


async def test_notification_ownership_and_auth(client, seeded_db):
    _, headers_a = await register_and_headers(client, email="notifa@example.com")
    _, headers_b = await register_and_headers(client, email="notifb@example.com")
    created = await client.post(
        "/api/v1/applications/", headers=headers_a, json={"scheme_id": "pm-kisan"}
    )
    notifications = await client.get("/api/v1/notifications/", headers=headers_a)
    notification_id = notifications.json()["items"][0]["id"]

    assert (
        await client.patch(
            f"/api/v1/notifications/{notification_id}/read", headers=headers_b
        )
    ).status_code == 404
    assert (
        await client.get("/api/v1/notifications/", headers=headers_b)
    ).json()["total"] == 0
    assert (
        await client.patch(
            "/api/v1/notifications/not-an-id/read", headers=headers_a
        )
    ).status_code == 400

    assert (await client.get("/api/v1/notifications/")).status_code == 401
    assert (await client.post("/api/v1/notifications/read-all")).status_code == 401
    assert created.json()["id"]
