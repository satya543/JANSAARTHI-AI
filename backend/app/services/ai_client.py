"""AI module integration interface and HTTP adapter.

The AI/RAG/OCR module is owned by 24501A0575 and exposed over HTTP. This
backend never implements OCR/RAG itself; it orchestrates communication through
the ``AIServiceProtocol`` abstraction with request validation, timeouts,
retries, correlation IDs, service authentication, and Prometheus metrics.

Default contract (paths relative to ``AI_SERVICE_BASE_URL`` + prefix
``AI_SERVICE_PATH_PREFIX``):

    POST /documents/process   -> AIProcessResult
    POST /documents/qa        -> AIQuestionResult
    POST /documents/summarize -> AISummarizeResult
    POST /documents/explain   -> AIExplainResult
    POST /documents/extract   -> AIExtractResult
    POST /chat                -> AIChatResult
    POST /compare             -> AICompareResult        (matches ai-engine)
    POST /draft-letter        -> AIDraftLetterResult    (matches ai-engine)

If ``AI_SERVICE_API_KEY`` is configured it is sent in
``AI_SERVICE_API_KEY_HEADER`` (default ``X-API-Key``).
"""

from __future__ import annotations

import asyncio
import logging
import time
from abc import ABC, abstractmethod

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import Settings
from app.core.exceptions import AIServiceError, AIServiceTimeoutError
from app.core.monitoring import (
    AI_SERVICE_FAILURES,
    AI_SERVICE_LATENCY,
    AI_SERVICE_UP,
)
from app.middleware.correlation import get_request_id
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

logger = logging.getLogger(__name__)

_RETRYABLE_STATUS_CODES = frozenset({502, 503, 504})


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

    async def compare_documents(self, payload: AICompareRequest) -> AICompareResult:
        raise AIServiceError(
            "Document comparison is not supported by the configured AI adapter",
            "ai_not_supported",
            status_code=501,
        )

    async def draft_letter(self, payload: AIDraftLetterRequest) -> AIDraftLetterResult:
        raise AIServiceError(
            "Draft letter generation is not supported by the configured AI adapter",
            "ai_not_supported",
            status_code=501,
        )


class HttpAIService(AIServiceProtocol):
    """Resilient HTTP adapter for the AI engine service."""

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
        self.api_key_header = settings.ai_service_api_key_header or "X-API-Key"
        self.max_retries = settings.ai_service_max_retries
        self.backoff_seconds = settings.ai_service_backoff_seconds
        self.transport = transport

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.api_key:
            headers[self.api_key_header] = self.api_key
        request_id = get_request_id()
        if request_id:
            headers["X-Request-ID"] = request_id
        return headers

    async def _post(self, path: str, payload: BaseModel, *, operation: str) -> dict:
        if not self.settings.ai_service_enabled:
            AI_SERVICE_FAILURES.labels(operation=operation, reason="ai_service_disabled").inc()
            AI_SERVICE_UP.set(0)
            raise AIServiceError(
                "AI service integration is disabled", "ai_service_disabled", status_code=503
            )

        url = f"{self.prefix}{path}"
        headers = self._headers()
        body = payload.model_dump(mode="json")
        attempts = max(0, int(self.max_retries)) + 1
        last_error: AIServiceError | AIServiceTimeoutError | None = None

        for attempt in range(attempts):
            start = time.perf_counter()
            try:
                async with httpx.AsyncClient(
                    base_url=self.base_url,
                    timeout=self.timeout,
                    transport=self.transport,
                ) as client:
                    response = await client.post(url, json=body, headers=headers)
                AI_SERVICE_LATENCY.labels(operation=operation).observe(
                    max(0.0, time.perf_counter() - start)
                )
                if response.status_code in _RETRYABLE_STATUS_CODES and attempt + 1 < attempts:
                    logger.warning(
                        "AI service returned retryable HTTP %s for %s (attempt %s/%s)",
                        response.status_code,
                        path,
                        attempt + 1,
                        attempts,
                    )
                    if self.backoff_seconds > 0:
                        await asyncio.sleep(self.backoff_seconds * (2**attempt))
                    continue
                response.raise_for_status()
                data = response.json()
            except httpx.TimeoutException as exc:
                AI_SERVICE_LATENCY.labels(operation=operation).observe(
                    max(0.0, time.perf_counter() - start)
                )
                last_error = AIServiceTimeoutError()
                if attempt + 1 < attempts:
                    logger.warning(
                        "AI service timed out for %s (attempt %s/%s)",
                        path,
                        attempt + 1,
                        attempts,
                    )
                    if self.backoff_seconds > 0:
                        await asyncio.sleep(self.backoff_seconds * (2**attempt))
                    continue
                logger.warning("AI service timed out for %s", path)
                AI_SERVICE_FAILURES.labels(operation=operation, reason="ai_service_timeout").inc()
                AI_SERVICE_UP.set(0)
                raise last_error from exc
            except httpx.HTTPStatusError as exc:
                logger.warning(
                    "AI service returned HTTP %s for %s", exc.response.status_code, path
                )
                AI_SERVICE_FAILURES.labels(operation=operation, reason="ai_service_error").inc()
                AI_SERVICE_UP.set(0)
                raise AIServiceError("The AI service returned an error.") from exc
            except httpx.HTTPError as exc:
                AI_SERVICE_LATENCY.labels(operation=operation).observe(
                    max(0.0, time.perf_counter() - start)
                )
                last_error = AIServiceError(
                    "The AI service is currently unavailable.", "ai_service_unavailable"
                )
                if attempt + 1 < attempts:
                    logger.warning(
                        "AI service request failed for %s (%s, attempt %s/%s)",
                        path,
                        type(exc).__name__,
                        attempt + 1,
                        attempts,
                    )
                    if self.backoff_seconds > 0:
                        await asyncio.sleep(self.backoff_seconds * (2**attempt))
                    continue
                logger.warning("AI service request failed for %s (%s)", path, type(exc).__name__)
                AI_SERVICE_FAILURES.labels(
                    operation=operation, reason="ai_service_unavailable"
                ).inc()
                AI_SERVICE_UP.set(0)
                raise last_error from exc
            except ValueError as exc:  # invalid JSON body
                logger.warning("AI service returned invalid JSON for %s", path)
                AI_SERVICE_FAILURES.labels(operation=operation, reason="ai_invalid_response").inc()
                AI_SERVICE_UP.set(0)
                raise AIServiceError(
                    "The AI service returned an invalid response.", "ai_invalid_response"
                ) from exc

            if not isinstance(data, dict):
                AI_SERVICE_FAILURES.labels(operation=operation, reason="ai_invalid_response").inc()
                AI_SERVICE_UP.set(0)
                raise AIServiceError(
                    "The AI service returned an invalid response.", "ai_invalid_response"
                )
            AI_SERVICE_UP.set(1)
            return data

        assert last_error is not None  # pragma: no cover
        raise last_error

    @staticmethod
    def _parse(model: type[BaseModel], data: dict, *, operation: str) -> BaseModel:
        try:
            return model.model_validate(data)
        except ValidationError as exc:
            logger.warning("AI service response failed validation for %s", model.__name__)
            AI_SERVICE_FAILURES.labels(operation=operation, reason="ai_invalid_response").inc()
            raise AIServiceError(
                "The AI service returned an invalid response.", "ai_invalid_response"
            ) from exc

    async def process_document(self, payload: AIProcessRequest) -> AIProcessResult:
        data = await self._post("/documents/process", payload, operation="process_document")
        return self._parse(AIProcessResult, data, operation="process_document")  # type: ignore[return-value]

    async def answer_question(self, payload: AIQuestionRequest) -> AIQuestionResult:
        data = await self._post("/documents/qa", payload, operation="answer_question")
        return self._parse(AIQuestionResult, data, operation="answer_question")  # type: ignore[return-value]

    async def summarize(self, payload: AISummarizeRequest) -> AISummarizeResult:
        data = await self._post("/documents/summarize", payload, operation="summarize")
        return self._parse(AISummarizeResult, data, operation="summarize")  # type: ignore[return-value]

    async def explain(self, payload: AIExplainRequest) -> AIExplainResult:
        data = await self._post("/documents/explain", payload, operation="explain")
        return self._parse(AIExplainResult, data, operation="explain")  # type: ignore[return-value]

    async def extract(self, payload: AIExtractRequest) -> AIExtractResult:
        data = await self._post("/documents/extract", payload, operation="extract")
        return self._parse(AIExtractResult, data, operation="extract")  # type: ignore[return-value]

    async def chat(self, payload: AIChatRequest) -> AIChatResult:
        data = await self._post("/chat", payload, operation="chat")
        return self._parse(AIChatResult, data, operation="chat")  # type: ignore[return-value]

    async def compare_documents(self, payload: AICompareRequest) -> AICompareResult:
        data = await self._post(
            "/compare",
            _CamelCompareBody(documentIds=payload.document_ids),
            operation="compare_documents",
        )
        return self._parse(AICompareResult, data, operation="compare_documents")  # type: ignore[return-value]

    async def draft_letter(self, payload: AIDraftLetterRequest) -> AIDraftLetterResult:
        data = await self._post(
            "/draft-letter",
            _CamelDraftLetterBody(
                schemeName=payload.scheme_name,
                applicantName=payload.applicant_name,
                applicantAddress=payload.applicant_address,
                documentId=payload.document_id,
                language=payload.language,
                extraDetails=payload.extra_details,
            ),
            operation="draft_letter",
        )
        return self._parse(AIDraftLetterResult, data, operation="draft_letter")  # type: ignore[return-value]


class _CamelCompareBody(BaseModel):
    documentIds: list[str]


class _CamelDraftLetterBody(BaseModel):
    schemeName: str
    applicantName: str
    applicantAddress: str
    documentId: str | None = None
    language: str = "en"
    extraDetails: dict[str, str] = {}
