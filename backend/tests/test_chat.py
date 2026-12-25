"""Chatbot endpoint tests."""

from __future__ import annotations

from app.core.exceptions import AIServiceError, AIServiceTimeoutError
from tests.helpers import register_and_headers


async def test_chat_query_with_ai_and_session_history(client, seeded_db, fake_ai):
    _, headers = await register_and_headers(client, email="chat@example.com")

    first = await client.post(
        "/api/v1/chat/query",
        headers=headers,
        json={"message": "What schemes are available for farmers?", "language": "en"},
    )
    assert first.status_code == 200, first.text
    body = first.json()
    assert body["provider"] == "ai"
    assert body["reply"] == "AI reply to: What schemes are available for farmers?"
    assert body["language"] == "en"
    assert body["suggestions"] == ["Check eligibility", "Upload documents"]
    assert body["session_id"] and body["user_message_id"] and body["assistant_message_id"]
    session_id = body["session_id"]

    method, payload = fake_ai.calls[0]
    assert method == "chat"
    assert payload.history == []
    assert payload.context is None
    assert payload.session_id == session_id

    second = await client.post(
        "/api/v1/chat/query",
        headers=headers,
        json={
            "message": "Tell me more",
            "session_id": session_id,
            "language": "hi",
            "scheme_id": "pm-kisan",
        },
    )
    assert second.status_code == 200
    follow_payload = fake_ai.calls[-1][1]
    assert [m.role for m in follow_payload.history] == ["user", "assistant"]
    assert follow_payload.history[0].content == "What schemes are available for farmers?"
    assert follow_payload.context["scheme_name"].startswith("Pradhan Mantri Kisan")
    assert follow_payload.language == "hi"
    assert second.json()["session_id"] == session_id

    sessions = await client.get("/api/v1/chat/history", headers=headers)
    assert sessions.status_code == 200
    body = sessions.json()
    assert body["session_id"] is None
    assert body["total"] == 1
    assert body["sessions"][0]["id"] == session_id
    assert body["sessions"][0]["message_count"] == 4
    assert body["sessions"][0]["last_message"].startswith("AI reply")
    assert body["messages"] == []

    messages = await client.get(
        f"/api/v1/chat/history?session_id={session_id}", headers=headers
    )
    assert messages.status_code == 200
    page = messages.json()
    assert page["total"] == 4
    assert page["pages"] == 1
    assert [m["role"] for m in page["messages"]] == ["user", "assistant", "user", "assistant"]
    assert page["messages"][0]["content"] == "What schemes are available for farmers?"
    assert page["messages"][3]["provider"] == "ai"

    paged = await client.get(
        f"/api/v1/chat/history?session_id={session_id}&page=1&page_size=2", headers=headers
    )
    assert paged.json()["total"] == 4
    assert paged.json()["pages"] == 2
    assert len(paged.json()["messages"]) == 2


async def test_chat_fallback_on_ai_error_and_timeout(client, seeded_db, fake_ai):
    _, headers = await register_and_headers(client, email="chatfallback@example.com")

    fake_ai.chat_fail_with = AIServiceError("AI down")
    response = await client.post(
        "/api/v1/chat/query",
        headers=headers,
        json={"message": "Tell me about farmer schemes", "language": "en"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["provider"] == "fallback"
    assert "PM-KISAN" in body["reply"] or "Pradhan Mantri Kisan" in body["reply"]
    assert body["suggestions"]

    fake_ai.chat_fail_with = AIServiceTimeoutError()
    timeout = await client.post(
        "/api/v1/chat/query",
        headers=headers,
        json={"message": "Hello there", "language": "en"},
    )
    assert timeout.status_code == 200
    fallback = timeout.json()
    assert fallback["provider"] == "fallback"
    assert "/api/v1/schemes/" in fallback["reply"]
    assert fallback["session_id"] != body["session_id"]

    # Fallback with explicit scheme context mentions the scheme.
    context_fallback = await client.post(
        "/api/v1/chat/query",
        headers=headers,
        json={"message": "Explain this", "scheme_id": "pm-kisan"},
    )
    assert context_fallback.status_code == 200
    assert "Pradhan Mantri Kisan" in context_fallback.json()["reply"]


async def test_chat_validation_and_ownership(client, seeded_db, fake_ai):
    _, headers_a = await register_and_headers(client, email="chata@example.com")
    _, headers_b = await register_and_headers(client, email="chatb@example.com")

    empty = await client.post("/api/v1/chat/query", headers=headers_a, json={"message": ""})
    assert empty.status_code == 422
    too_long = await client.post(
        "/api/v1/chat/query", headers=headers_a, json={"message": "x" * 2001}
    )
    assert too_long.status_code == 422
    unknown_scheme = await client.post(
        "/api/v1/chat/query",
        headers=headers_a,
        json={"message": "Hello", "scheme_id": "unknown"},
    )
    assert unknown_scheme.status_code == 404

    created = await client.post(
        "/api/v1/chat/query", headers=headers_a, json={"message": "Hello"}
    )
    session_id = created.json()["session_id"]

    hijack = await client.post(
        "/api/v1/chat/query",
        headers=headers_b,
        json={"message": "Hi", "session_id": session_id},
    )
    assert hijack.status_code == 404
    assert hijack.json()["error_code"] == "chat_session_not_found"

    read = await client.get(
        f"/api/v1/chat/history?session_id={session_id}", headers=headers_b
    )
    assert read.status_code == 404

    invalid_id = await client.get(
        "/api/v1/chat/history?session_id=not-an-id", headers=headers_a
    )
    assert invalid_id.status_code == 400

    empty_history = await client.get("/api/v1/chat/history", headers=headers_b)
    assert empty_history.status_code == 200
    assert empty_history.json()["total"] == 0
    assert empty_history.json()["sessions"] == []


async def test_chat_requires_auth(client, seeded_db):
    assert (await client.post("/api/v1/chat/query", json={"message": "Hi"})).status_code == 401
    assert (await client.get("/api/v1/chat/history")).status_code == 401
