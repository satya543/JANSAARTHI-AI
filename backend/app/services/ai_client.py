"""AI module integration interface and HTTP adapter.

The AI/RAG/OCR module is owned by 24501A0575 and exposed over HTTP.  This
backend never implements OCR/RAG itself; it talks to the AI service through
the ``AIServiceProtocol`` abstraction so it can be mocked in tests and swapped
without touching route or business logic.

Default contract (paths relative to ``AI_SERVICE_BASE_URL`` + prefix
``AI_SERVICE_PATH_PREFIX``, default ``/api/v1``):

    POST /documents/process  -> AIProcessResult
    POST /documents/qa       -> AIQuestionResult
    POST /documents/summarize-> AISummarizeResult
    POST /documents/explain  -> AIExplainResult
    POST /documents/extract  -> AIExtractResult
    POST /chat               -> AIChatResult

All requests are JSON; document payloads include ``content_base64``.
If ``AI_SERVICE_API_KEY`` is configured it is sent as ``X-API-Key``.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import Settings
from app.core.exceptions import AIServiceError, AIServiceTimeoutError
from app.schemas.ai import (
    AIChatRequest,
    AIChatResult,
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

logger = logging.getLogger(__name__)


class AIServiceProtocol(ABC):
    """Contract implemented by the AI module adapter."""

    @abstractmethod
    async def process_document(self, payload: AIProcessRequest) -> AIProcessResult:
        raise NotImplementedError

    @abstractmethod
    async def answer_question(self, payload: AIQuestionRequest) -> AIQuestionResult:
        raise NotImplementedError

    @abstractmethod
    async def summarize(self, payload: AISummarizeRequest) -> AISummarizeResult:
        raise NotImplementedError

    @abstractmethod
    async def explain(self, payload: AIExplainRequest) -> AIExplainResult:
        raise NotImplementedError

    @abstractmethod
    async def extract(self, payload: AIExtractRequest) -> AIExtractResult:
        raise NotImplementedError

    @abstractmethod
    async def chat(self, payload: AIChatRequest) -> AIChatResult:
        raise NotImplementedError


class HttpAIService(AIServiceProtocol):
    """HTTP adapter for the AI module."""

    def __init__(
        self,
        settings: Settings,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.settings = settings
        self.base_url = settings.ai_service_base_url.rstrip("/")
        self.prefix = "/" + settings.ai_service_path_prefix.strip("/")
        self.timeout = settings.ai_service_timeout_seconds
        self.api_key = settings.ai_service_api_key
        self.transport = transport

    async def _post(self, path: str, payload: BaseModel) -> dict:
        if not self.settings.ai_service_enabled:
            raise AIServiceError(
                "AI service integration is disabled", "ai_service_disabled", status_code=503
            )

        url = f"{self.prefix}{path}"
        headers = {"Accept": "application/json"}
        if self.api_key:
            headers["X-API-Key"] = self.api_key

        try:
            async with httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout,
                transport=self.transport,
            ) as client:
                response = await client.post(
                    url,
                    json=payload.model_dump(mode="json"),
                    headers=headers,
                )
                response.raise_for_status()
                data = response.json()
        except httpx.TimeoutException as exc:
            logger.warning("AI service timed out for %s", path)
            raise AIServiceTimeoutError() from exc
        except httpx.HTTPStatusError as exc:
            logger.warning(
                "AI service returned HTTP %s for %s", exc.response.status_code, path
            )
            raise AIServiceError("The AI service returned an error.") from exc
        except httpx.HTTPError as exc:
            logger.warning("AI service request failed for %s (%s)", path, type(exc).__name__)
            raise AIServiceError(
                "The AI service is currently unavailable.", "ai_service_unavailable"
            ) from exc
        except ValueError as exc:  # invalid JSON body
            logger.warning("AI service returned invalid JSON for %s", path)
            raise AIServiceError(
                "The AI service returned an invalid response.", "ai_invalid_response"
            ) from exc

        if not isinstance(data, dict):
            raise AIServiceError(
                "The AI service returned an invalid response.", "ai_invalid_response"
            )
        return data

    @staticmethod
    def _parse(model: type[BaseModel], data: dict) -> BaseModel:
        try:
            return model.model_validate(data)
        except ValidationError as exc:
            logger.warning("AI service response failed validation for %s", model.__name__)
            raise AIServiceError(
                "The AI service returned an invalid response.", "ai_invalid_response"
            ) from exc

    async def process_document(self, payload: AIProcessRequest) -> AIProcessResult:
        data = await self._post("/documents/process", payload)
        return self._parse(AIProcessResult, data)  # type: ignore[return-value]

    async def answer_question(self, payload: AIQuestionRequest) -> AIQuestionResult:
        data = await self._post("/documents/qa", payload)
        return self._parse(AIQuestionResult, data)  # type: ignore[return-value]

    async def summarize(self, payload: AISummarizeRequest) -> AISummarizeResult:
        data = await self._post("/documents/summarize", payload)
        return self._parse(AISummarizeResult, data)  # type: ignore[return-value]

    async def explain(self, payload: AIExplainRequest) -> AIExplainResult:
        data = await self._post("/documents/explain", payload)
        return self._parse(AIExplainResult, data)  # type: ignore[return-value]

    async def extract(self, payload: AIExtractRequest) -> AIExtractResult:
        data = await self._post("/documents/extract", payload)
        return self._parse(AIExtractResult, data)  # type: ignore[return-value]

    async def chat(self, payload: AIChatRequest) -> AIChatResult:
        data = await self._post("/chat", payload)
        return self._parse(AIChatResult, data)  # type: ignore[return-value]
