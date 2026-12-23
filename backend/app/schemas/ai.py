"""AI integration schemas (API-facing + internal service contract).

The internal request/result models define the contract between this backend
and the AI module owned by 24501A0575.  See docs/coordination/24501A05B6.md.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field

from app.schemas.common import APIModel, RequestModel

# ---------------------------------------------------------------------------
# API-facing request/response schemas
# ---------------------------------------------------------------------------


class AskDocumentRequest(RequestModel):
    question: str = Field(min_length=1, max_length=2000)
    language: str = Field(default="en", min_length=2, max_length=32)


class DocumentAnswerResponse(APIModel):
    document_id: str
    answer: str
    language: str
    sources: list[str] = []
    provider: str | None = None


class SummarizeDocumentRequest(RequestModel):
    language: str = Field(default="en", min_length=2, max_length=32)
    max_length: int | None = Field(default=None, ge=20, le=2000)


class DocumentSummaryResponse(APIModel):
    document_id: str
    summary: str
    language: str
    provider: str | None = None


class ExplainDocumentRequest(RequestModel):
    target_language: str = Field(min_length=2, max_length=32)
    reading_level: Literal["simple", "detailed"] = "simple"


class DocumentExplanationResponse(APIModel):
    document_id: str
    explanation: str
    target_language: str
    provider: str | None = None


class ExtractDocumentRequest(RequestModel):
    fields: list[str] = Field(default_factory=list, max_length=50)


class DocumentExtractionResponse(APIModel):
    document_id: str
    extracted_data: dict[str, Any] = {}
    missing_fields: list[str] = []
    provider: str | None = None


# ---------------------------------------------------------------------------
# Internal AI service contract
# ---------------------------------------------------------------------------


class AIProcessRequest(RequestModel):
    document_id: str
    filename: str
    content_type: str
    content_base64: str
    language: str = "en"


class AIQuestionRequest(RequestModel):
    document_id: str
    filename: str
    content_type: str
    content_base64: str
    question: str
    language: str = "en"


class AISummarizeRequest(RequestModel):
    document_id: str
    filename: str
    content_type: str
    content_base64: str
    language: str = "en"
    max_length: int | None = None


class AIExplainRequest(RequestModel):
    document_id: str
    filename: str
    content_type: str
    content_base64: str
    target_language: str
    reading_level: Literal["simple", "detailed"] = "simple"


class AIExtractRequest(RequestModel):
    document_id: str
    filename: str
    content_type: str
    content_base64: str
    fields: list[str] = Field(default_factory=list)


class AIChatMessage(APIModel):
    role: str
    content: str


class AIChatRequest(RequestModel):
    session_id: str | None = None
    message: str
    language: str = "en"
    history: list[AIChatMessage] = Field(default_factory=list)
    context: dict[str, Any] | None = None


class AIProcessResult(APIModel):
    document_type: str | None = None
    extracted_data: dict[str, Any] = {}
    summary: str | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)
    provider: str | None = None


class AIQuestionResult(APIModel):
    answer: str
    language: str | None = None
    sources: list[str] = []
    provider: str | None = None


class AISummarizeResult(APIModel):
    summary: str
    language: str | None = None
    provider: str | None = None


class AIExplainResult(APIModel):
    explanation: str
    target_language: str | None = None
    provider: str | None = None


class AIExtractResult(APIModel):
    extracted_data: dict[str, Any] = {}
    missing_fields: list[str] = []
    provider: str | None = None


class AIChatResult(APIModel):
    reply: str
    language: str | None = None
    suggestions: list[str] = []
    provider: str | None = None
