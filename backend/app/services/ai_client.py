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
from typing import Any

import httpx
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
from pydantic import BaseModel, ValidationError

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


class HybridAIService(HttpAIService):
    """HTTP AI client with direct in-process RAGPipeline fallback (Jina + Supabase + Gemini)."""

    def __init__(self, settings: Settings) -> None:
        super().__init__(settings)
        self._rag_pipeline: Any = None

    def _get_rag_pipeline(self) -> Any:
        if self._rag_pipeline is not None:
            return self._rag_pipeline
        import sys
        from pathlib import Path

        from dotenv import load_dotenv

        repo_root = Path(__file__).resolve().parents[3]
        load_dotenv(repo_root / ".env", override=False)
        load_dotenv(repo_root / "backend" / ".env", override=False)

        ai_engine_dir = str(repo_root / "ai-engine")
        if ai_engine_dir not in sys.path:
            sys.path.insert(0, ai_engine_dir)

        from jansaarthi_ai.config import get_ai_config
        from jansaarthi_ai.rag import RAGPipeline

        cfg = get_ai_config()
        if not cfg.supabase_url and self.settings.supabase_url:
            cfg.supabase_url = self.settings.supabase_url
        if not cfg.supabase_service_role_key and self.settings.supabase_service_role_key:
            cfg.supabase_service_role_key = self.settings.supabase_service_role_key
        self._rag_pipeline = RAGPipeline(config=cfg)
        return self._rag_pipeline

    def _local_rag_chat(self, payload: AIChatRequest) -> AIChatResult:
        pipeline = self._get_rag_pipeline()
        from jansaarthi_ai.schemas import ExplanationMode, LanguageCode, RAGQueryRequest

        lang_map = {
            "en": LanguageCode.EN,
            "hi": LanguageCode.HI,
            "te": LanguageCode.TE,
        }
        lang = lang_map.get((payload.language or "en").lower()[:2], LanguageCode.EN)
        scheme_id = None
        if payload.context and isinstance(payload.context, dict):
            scheme_id = payload.context.get("scheme_id")

        rag_res = pipeline.answer_question(
            RAGQueryRequest(
                query=payload.message,
                language=lang,
                conversation_id=payload.session_id,
                scheme_id=str(scheme_id) if scheme_id else None,
                explanation_mode=ExplanationMode.SIMPLE,
                top_k=5,
            )
        )
        citations = [
            {
                "title": c.title,
                "source_document_id": c.source_document_id,
                "page_number": c.page_number,
                "evidence_snippet": c.evidence_snippet,
                "score": c.score,
                "source_url": c.source_url,
                "scheme_url": c.scheme_url,
            }
            for c in (rag_res.citations or [])
        ]
        suggestions = [
            "What documents are required?",
            "Am I eligible for this scheme?",
            "Show official application steps",
        ]
        return AIChatResult(
            reply=rag_res.answer,
            language=rag_res.language.value if hasattr(rag_res.language, "value") else str(rag_res.language),
            suggestions=suggestions,
            provider=f"rag:{rag_res.provider_used}",
            model_used=rag_res.model_used,
            token_usage=rag_res.token_usage,
            citations=citations,
        )

    @staticmethod
    def _extract_structured_fields(text: str, filename: str = "") -> tuple[str, dict[str, Any]]:
        """Extract common Indian government document fields from OCR text."""
        import re

        extracted: dict[str, Any] = {}
        lower = text.lower()
        fname_lower = (filename or "").lower()

        doc_type = "other"
        if "aadhaar" in lower or "uidai" in lower or "aadhaar" in fname_lower:
            doc_type = "aadhaar"
        elif "income tax" in lower or "permanent account" in lower or "pan" in fname_lower:
            doc_type = "pan"
        elif "income certificate" in lower or "annual income" in lower or "income" in fname_lower:
            doc_type = "income_certificate"
        elif "caste" in lower or "community" in lower:
            doc_type = "caste_certificate"
        elif "ration" in lower:
            doc_type = "ration_card"
        elif "domicile" in lower or "residence" in lower:
            doc_type = "domicile"

        patterns = {
            "Name": r"(?:Name|Applicant Name)\s*[:\-]\s*([A-Za-z .]{2,60})",
            "Annual Income": r"(?:Annual Income|Income)\s*[:\-]\s*(?:Rs\.?|INR|₹)?\s*([\d,]+(?:\.\d{1,2})?)",
            "Certificate No": r"(?:Certificate No\.?|Cert No\.?|Ref No\.?)\s*[:\-]\s*([A-Za-z0-9\-/]{4,40})",
            "District": r"(?:District|Dist\.?)\s*[:\-]\s*([A-Za-z ]{2,40})",
            "State": r"(?:Government of|State)\s*[:\-]?\s*([A-Za-z ]{3,40})",
            "PAN Number": r"\b([A-Z]{5}[0-9]{4}[A-Z])\b",
            "Aadhaar (Masked)": r"\b(\d{4}\s?\d{4}\s?\d{4})\b",
        }
        for label, pat in patterns.items():
            m = re.search(pat, text, flags=re.IGNORECASE)
            if m:
                val = m.group(1).strip()
                if label == "Aadhaar (Masked)" and len(re.sub(r"\D", "", val)) == 12:
                    digits = re.sub(r"\D", "", val)
                    val = f"XXXX-XXXX-{digits[-4:]}"
                if val:
                    extracted[label] = val

        if text.strip():
            extracted["OCR Text Preview"] = text.strip()[:300]
        return doc_type, extracted

    async def process_document(self, payload: AIProcessRequest) -> AIProcessResult:
        if self.settings.ai_service_enabled and "127.0.0.1:8001" not in self.base_url:
            try:
                return await super().process_document(payload)
            except (AIServiceError, AIServiceTimeoutError) as exc:
                logger.warning("Remote AI HTTP failed (%s); falling back to Docker OCR", exc.error_code)

        import base64

        try:
            raw_bytes = base64.b64decode(payload.content_base64)
        except Exception as exc:
            raise AIServiceError("Invalid document encoding for OCR.", "invalid_document_encoding") from exc

        ocr_url = f"{self.settings.ocr_service_url.rstrip('/')}/ocr/extract"
        lang_map = {"en": "eng", "hi": "hin", "te": "tel"}
        req_lang = lang_map.get((payload.language or "en").lower()[:2], "eng")
        languages = f"{req_lang}+hin+tel" if req_lang == "eng" else f"{req_lang}+eng"

        try:
            async with httpx.AsyncClient(timeout=self.settings.ocr_timeout_seconds) as client:
                resp = await client.post(
                    ocr_url,
                    files={"file": (payload.filename or "document.pdf", raw_bytes, payload.content_type or "application/pdf")},
                    data={"languages": languages},
                )
            resp.raise_for_status()
            ocr_data = resp.json()
        except httpx.TimeoutException as exc:
            AI_SERVICE_UP.set(0)
            raise AIServiceTimeoutError("OCR service timed out.") from exc
        except Exception as exc:
            logger.warning("Docker OCR call failed (%s: %s)", type(exc).__name__, exc)
            AI_SERVICE_UP.set(0)
            raise AIServiceError("The OCR service is currently unavailable.", "ai_service_unavailable") from exc

        AI_SERVICE_UP.set(1)
        text = str(ocr_data.get("text") or "")
        doc_type, extracted = self._extract_structured_fields(text, payload.filename)
        pages = ocr_data.get("pages") or []
        confs = [float(p["confidence"]) for p in pages if isinstance(p, dict) and p.get("confidence") is not None]
        avg_conf = round(min(1.0, max(0.0, (sum(confs) / len(confs)) / 100.0)), 3) if confs else (0.9 if text.strip() else 0.0)
        summary = (
            f"Extracted {len(extracted)} field(s) across {ocr_data.get('page_count', 1)} page(s) using Tesseract OCR."
            if text.strip()
            else "OCR completed, but no readable text was detected."
        )
        return AIProcessResult(
            document_type=doc_type,
            extracted_data=extracted,
            summary=summary,
            confidence=avg_conf,
            provider="docker-tesseract-ocr",
        )

    async def chat(self, payload: AIChatRequest) -> AIChatResult:
        if self.settings.ai_service_enabled and "127.0.0.1:8001" not in self.base_url:
            try:
                return await super().chat(payload)
            except (AIServiceError, AIServiceTimeoutError) as exc:
                logger.warning("Remote AI HTTP failed (%s); falling back to local RAGPipeline", exc.error_code)

        try:
            result = await asyncio.to_thread(self._local_rag_chat, payload)
            AI_SERVICE_UP.set(1)
            return result
        except Exception as exc:
            logger.warning("Local RAGPipeline failed (%s: %s)", type(exc).__name__, exc)
            AI_SERVICE_UP.set(0)
            raise AIServiceError(
                "The AI service is currently unavailable.", "ai_service_unavailable"
            ) from exc
