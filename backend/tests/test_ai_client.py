"""HTTP AI adapter contract, timeout, and error-handling tests."""

from __future__ import annotations

import json

import httpx
import pytest

from app.core.exceptions import AIServiceError, AIServiceTimeoutError
from app.schemas.ai import (
    AIChatMessage,
    AIChatRequest,
    AIExplainRequest,
    AIExtractRequest,
    AIProcessRequest,
    AIQuestionRequest,
    AISummarizeRequest,
)
from app.services.ai_client import HttpAIService

PROCESS_PAYLOAD = AIProcessRequest(
    document_id="doc1",
    filename="aadhaar.pdf",
    content_type="application/pdf",
    content_base64="YWJjZA==",
    language="en",
)


def _service(settings, handler):
    return HttpAIService(settings, transport=httpx.MockTransport(handler))


async def test_process_document_success_and_headers(settings):
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(
            200,
            json={
                "document_type": "aadhaar",
                "extracted_data": {"name": "Asha"},
                "summary": "Aadhaar card",
                "confidence": 0.88,
                "provider": "ai-module",
            },
        )

    service = _service(settings, handler)
    result = await service.process_document(PROCESS_PAYLOAD)
    assert result.document_type == "aadhaar"
    assert result.extracted_data == {"name": "Asha"}
    assert result.confidence == 0.88
    assert result.provider == "ai-module"

    request = captured[0]
    assert request.method == "POST"
    assert request.url.path == "/api/v1/documents/process"
    assert request.headers["x-api-key"] == "test-ai-key"
    body = json.loads(request.content)
    assert body["document_id"] == "doc1"
    assert body["content_base64"] == "YWJjZA=="
    assert body["language"] == "en"


async def test_all_ai_methods_map_to_expected_paths(settings):
    paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        if request.url.path.endswith("/documents/qa"):
            return httpx.Response(200, json={"answer": "42", "language": "en", "sources": ["p1"]})
        if request.url.path.endswith("/documents/summarize"):
            return httpx.Response(200, json={"summary": "Short", "language": "hi"})
        if request.url.path.endswith("/documents/explain"):
            return httpx.Response(200, json={"explanation": "Easy", "target_language": "te"})
        if request.url.path.endswith("/documents/extract"):
            return httpx.Response(200, json={"extracted_data": {"name": "Asha"}, "missing_fields": ["dob"]})
        if request.url.path.endswith("/chat"):
            return httpx.Response(200, json={"reply": "Hello", "language": "en", "suggestions": ["a"]})
        return httpx.Response(404)

    service = _service(settings, handler)
    common = {
        "document_id": "doc1",
        "filename": "a.pdf",
        "content_type": "application/pdf",
        "content_base64": "YWJj",
    }
    qa = await service.answer_question(
        AIQuestionRequest(**common, question="What is this?", language="en")
    )
    assert qa.answer == "42" and qa.sources == ["p1"]

    summary = await service.summarize(
        AISummarizeRequest(**common, language="hi", max_length=100)
    )
    assert summary.summary == "Short" and summary.language == "hi"

    explain = await service.explain(
        AIExplainRequest(**common, target_language="te", reading_level="simple")
    )
    assert explain.explanation == "Easy" and explain.target_language == "te"

    extract = await service.extract(AIExtractRequest(**common, fields=["name"]))
    assert extract.extracted_data == {"name": "Asha"}
    assert extract.missing_fields == ["dob"]

    chat = await service.chat(
        AIChatRequest(
            session_id="s1",
            message="Hi",
            language="en",
            history=[AIChatMessage(role="user", content="Earlier")],
        )
    )
    assert chat.reply == "Hello" and chat.suggestions == ["a"]

    assert paths == [
        "/api/v1/documents/qa",
        "/api/v1/documents/summarize",
        "/api/v1/documents/explain",
        "/api/v1/documents/extract",
        "/api/v1/chat",
    ]


async def test_ai_timeout_raises_specific_error(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    service = _service(settings, handler)
    with pytest.raises(AIServiceTimeoutError) as exc_info:
        await service.process_document(PROCESS_PAYLOAD)
    assert exc_info.value.status_code == 504
    assert exc_info.value.error_code == "ai_service_timeout"


async def test_ai_http_error_maps_to_bad_gateway(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"detail": "internal AI error"})

    service = _service(settings, handler)
    with pytest.raises(AIServiceError) as exc_info:
        await service.process_document(PROCESS_PAYLOAD)
    assert exc_info.value.status_code == 502
    assert exc_info.value.error_code == "ai_service_error"
    assert "internal AI error" not in exc_info.value.message


async def test_ai_connection_error_maps_to_unavailable(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    service = _service(settings, handler)
    with pytest.raises(AIServiceError) as exc_info:
        await service.answer_question(
            AIQuestionRequest(
                document_id="d",
                filename="f.pdf",
                content_type="application/pdf",
                content_base64="YQ==",
                question="q",
            )
        )
    assert exc_info.value.status_code == 502
    assert exc_info.value.error_code == "ai_service_unavailable"


async def test_ai_invalid_json_and_invalid_schema(settings):
    def invalid_json(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="not json at all")

    service = _service(settings, invalid_json)
    with pytest.raises(AIServiceError) as json_error:
        await service.process_document(PROCESS_PAYLOAD)
    assert json_error.value.error_code == "ai_invalid_response"

    def invalid_schema(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"unexpected": "fields"})

    service = _service(settings, invalid_schema)
    with pytest.raises(AIServiceError) as schema_error:
        await service.answer_question(
            AIQuestionRequest(
                document_id="d",
                filename="f.pdf",
                content_type="application/pdf",
                content_base64="YQ==",
                question="q",
            )
        )
    assert schema_error.value.error_code == "ai_invalid_response"


async def test_ai_disabled_and_no_api_key(settings):
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(200, json={"document_type": "other"})

    disabled_settings = settings.model_copy(update={"ai_service_enabled": False})
    service = _service(disabled_settings, handler)
    with pytest.raises(AIServiceError) as exc_info:
        await service.process_document(PROCESS_PAYLOAD)
    assert exc_info.value.status_code == 503
    assert exc_info.value.error_code == "ai_service_disabled"
    assert calls == 0

    no_key_settings = settings.model_copy(update={"ai_service_api_key": None})
    captured: list[httpx.Request] = []

    def capture(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(200, json={"document_type": "other"})

    service = _service(no_key_settings, capture)
    await service.process_document(PROCESS_PAYLOAD)
    assert "x-api-key" not in captured[0].headers


async def test_ai_custom_prefix(settings):
    captured: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request.url.path)
        return httpx.Response(200, json={"reply": "Hi"})

    custom = settings.model_copy(
        update={"ai_service_path_prefix": "/internal/ai/", "ai_service_base_url": "http://ai.local/"}
    )
    service = _service(custom, handler)
    result = await service.chat(AIChatRequest(message="Hello"))
    assert result.reply == "Hi"
    assert captured == ["/internal/ai/chat"]
