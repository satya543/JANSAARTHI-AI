"""Deterministic fake AI module adapter for tests."""

from __future__ import annotations

from typing import Any

from app.schemas.ai import (
    AIChatRequest,
    AIChatResult,
    AICompareRequest,
    AICompareResult,
    AIDraftLetterRequest,
    AIDraftLetterResult,
    AIExplainRequest,
    AIExplainResult,
    AIExtractRequest,
    AIExtractResult,
    AIProcessRequest,
    AIProcessResult,
    AIQuestionRequest,
    AIQuestionResult,
    AISummarizeRequest,
    AISummarizeResult,
)
from app.services.ai_client import AIServiceProtocol


class FakeAIService(AIServiceProtocol):
    def __init__(self) -> None:
        self.fail_with: Exception | None = None
        self.chat_fail_with: Exception | None = None
        self.calls: list[tuple[str, Any]] = []

    def _maybe_fail(self) -> None:
        if self.fail_with is not None:
            raise self.fail_with

    async def process_document(self, payload: AIProcessRequest) -> AIProcessResult:
        self.calls.append(("process_document", payload))
        self._maybe_fail()
        return AIProcessResult(
            document_type="aadhaar",
            extracted_data={"name": "Test Citizen", "document_number": "XXXX1234"},
            summary="Sample processed document summary",
            confidence=0.92,
            provider="fake-ai",
        )

    async def answer_question(self, payload: AIQuestionRequest) -> AIQuestionResult:
        self.calls.append(("answer_question", payload))
        self._maybe_fail()
        return AIQuestionResult(
            answer=f"Answer to: {payload.question}",
            language=payload.language,
            sources=["page 1"],
            provider="fake-ai",
        )

    async def summarize(self, payload: AISummarizeRequest) -> AISummarizeResult:
        self.calls.append(("summarize", payload))
        self._maybe_fail()
        return AISummarizeResult(
            summary="This is a short summary.",
            language=payload.language,
            provider="fake-ai",
        )

    async def explain(self, payload: AIExplainRequest) -> AIExplainResult:
        self.calls.append(("explain", payload))
        self._maybe_fail()
        return AIExplainResult(
            explanation="Simple explanation of the document.",
            target_language=payload.target_language,
            provider="fake-ai",
        )

    async def extract(self, payload: AIExtractRequest) -> AIExtractResult:
        self.calls.append(("extract", payload))
        self._maybe_fail()
        return AIExtractResult(
            extracted_data={"name": "Test Citizen"} if not payload.fields else {field: "value" for field in payload.fields},
            missing_fields=[],
            provider="fake-ai",
        )

    async def chat(self, payload: AIChatRequest) -> AIChatResult:
        self.calls.append(("chat", payload))
        if self.chat_fail_with is not None:
            raise self.chat_fail_with
        return AIChatResult(
            reply=f"AI reply to: {payload.message}",
            language=payload.language,
            suggestions=["Check eligibility", "Upload documents"],
            provider="fake-ai",
        )

    async def compare_documents(self, payload: AICompareRequest) -> AICompareResult:
        self.calls.append(("compare_documents", payload))
        self._maybe_fail()
        return AICompareResult(
            versions=[{"document_id": did} for did in payload.document_ids],
            legal_applicability_notice="Verify latest official gazette.",
            summary="Documents compared successfully.",
        )

    async def draft_letter(self, payload: AIDraftLetterRequest) -> AIDraftLetterResult:
        self.calls.append(("draft_letter", payload))
        self._maybe_fail()
        return AIDraftLetterResult(
            subject=f"Application for {payload.scheme_name}",
            letter_body="Draft letter body.",
            language=payload.language,
        )
