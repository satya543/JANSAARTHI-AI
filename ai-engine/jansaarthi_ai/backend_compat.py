"""Backend-compatible FastAPI router for the canonical `jansaarthi_ai` engine.

Matches the HTTP contract consumed by `backend/app/services/ai_client.py`:
- POST /documents/process
- POST /documents/qa
- POST /documents/summarize
- POST /documents/explain
- POST /documents/extract
"""

from __future__ import annotations

import base64
import tempfile
from pathlib import Path
from typing import Any

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from jansaarthi_ai.ingestion import UnsupportedDocumentError
from jansaarthi_ai.schemas import ExplanationMode, LanguageCode, RAGQueryRequest
from jansaarthi_ai.service import JanSaarthiAIService


class Base64DocumentPayload(BaseModel):
    document_id: str
    filename: str
    content_type: str = "application/pdf"
    content_base64: str
    language: str = "en"
    user_consent: bool = False


class Base64QuestionPayload(Base64DocumentPayload):
    question: str = Field(..., min_length=1)


class Base64SummarizePayload(Base64DocumentPayload):
    max_length: int | None = None


class Base64ExplainPayload(Base64DocumentPayload):
    target_language: str = "en"
    reading_level: str = "simple"


class Base64ExtractPayload(Base64DocumentPayload):
    fields: list[str] = Field(default_factory=list)


def _decode_to_temp_file(filename: str, content_base64: str) -> Path:
    suffix = Path(filename or "document.pdf").suffix or ".pdf"
    raw = base64.b64decode(content_base64, validate=True)
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(raw)
        return Path(tmp.name)


def _to_lang(code: str) -> LanguageCode:
    normalized = (code or "en").strip().lower()[:2]
    try:
        return LanguageCode(normalized)
    except ValueError:
        return LanguageCode.EN


def _to_mode(level: str) -> ExplanationMode:
    mapping = {
        "official": ExplanationMode.OFFICIAL,
        "simple": ExplanationMode.SIMPLE,
        "step_by_step": ExplanationMode.STEP_BY_STEP,
        "practical_examples": ExplanationMode.PRACTICAL_EXAMPLES,
    }
    return mapping.get((level or "simple").strip().lower(), ExplanationMode.SIMPLE)


def _err(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"success": False, "error": {"code": code, "message": message}},
    )


def create_backend_compat_router(
    service: JanSaarthiAIService | None = None,
) -> APIRouter:
    """Create router matching `backend/app/services/ai_client.py` endpoints."""
    ai_service = service or JanSaarthiAIService()
    router = APIRouter(tags=["backend-compat"])

    def _ingest_temp(req: Base64DocumentPayload) -> tuple[Any, Path]:
        tmp_path = _decode_to_temp_file(req.filename, req.content_base64)
        processed, _ = ai_service.ingest_and_index_file(
            file_path=tmp_path,
            document_id=req.document_id,
            user_consent=req.user_consent,
        )
        return processed, tmp_path

    @router.post("/documents/process")
    def process_document(req: Base64DocumentPayload):
        tmp_path: Path | None = None
        try:
            processed, tmp_path = _ingest_temp(req)
            intel = ai_service.analyze_document(req.document_id)
            return {
                "document_type": processed.metadata.document_type,
                "extracted_data": intel.model_dump(mode="json"),
                "summary": intel.summary_simple,
                "confidence": 0.9,
                "provider": "jansaarthi-ai-canonical",
            }
        except PermissionError as exc:
            return _err(403, "CONSENT_REQUIRED", str(exc))
        except UnsupportedDocumentError as exc:
            return _err(400, "UNSUPPORTED_DOCUMENT", str(exc))
        except ValueError as exc:
            return _err(400, "INVALID_PAYLOAD", str(exc))
        finally:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)

    @router.post("/documents/qa")
    def qa_document(req: Base64QuestionPayload):
        tmp_path: Path | None = None
        try:
            _, tmp_path = _ingest_temp(req)
            ans = ai_service.ask(
                RAGQueryRequest(
                    query=req.question,
                    document_id=req.document_id,
                    language=_to_lang(req.language),
                )
            )
            return {
                "answer": ans.answer,
                "citations": [c.model_dump(mode="json") for c in ans.citations],
                "confidence": 0.0 if ans.safe_refusal_triggered else ans.confidence,
                "provider": "jansaarthi-ai-canonical",
            }
        except PermissionError as exc:
            return _err(403, "CONSENT_REQUIRED", str(exc))
        except UnsupportedDocumentError as exc:
            return _err(400, "UNSUPPORTED_DOCUMENT", str(exc))
        finally:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)

    @router.post("/documents/summarize")
    def summarize_document(req: Base64SummarizePayload):
        tmp_path: Path | None = None
        try:
            _, tmp_path = _ingest_temp(req)
            intel = ai_service.analyze_document(req.document_id)
            summary = intel.summary_simple
            if req.max_length and len(summary) > req.max_length:
                summary = summary[: req.max_length].rstrip() + "..."
            return {"summary": summary, "provider": "jansaarthi-ai-canonical"}
        except PermissionError as exc:
            return _err(403, "CONSENT_REQUIRED", str(exc))
        except UnsupportedDocumentError as exc:
            return _err(400, "UNSUPPORTED_DOCUMENT", str(exc))
        finally:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)

    @router.post("/documents/explain")
    def explain_document(req: Base64ExplainPayload):
        tmp_path: Path | None = None
        try:
            _, tmp_path = _ingest_temp(req)
            ans = ai_service.ask(
                RAGQueryRequest(
                    query="Explain this document clearly for a citizen.",
                    document_id=req.document_id,
                    language=_to_lang(req.target_language or req.language),
                    explanation_mode=_to_mode(req.reading_level),
                )
            )
            return {
                "explanation": ans.answer,
                "language": ans.language.value,
                "citations": [c.model_dump(mode="json") for c in ans.citations],
                "provider": "jansaarthi-ai-canonical",
            }
        except PermissionError as exc:
            return _err(403, "CONSENT_REQUIRED", str(exc))
        except UnsupportedDocumentError as exc:
            return _err(400, "UNSUPPORTED_DOCUMENT", str(exc))
        finally:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)

    @router.post("/documents/extract")
    def extract_fields(req: Base64ExtractPayload):
        tmp_path: Path | None = None
        try:
            _, tmp_path = _ingest_temp(req)
            intel = ai_service.analyze_document(req.document_id)
            data = intel.model_dump(mode="json")
            if req.fields:
                data = {k: v for k, v in data.items() if k in req.fields}
            return {
                "extracted_data": data,
                "provider": "jansaarthi-ai-canonical",
            }
        except PermissionError as exc:
            return _err(403, "CONSENT_REQUIRED", str(exc))
        except UnsupportedDocumentError as exc:
            return _err(400, "UNSUPPORTED_DOCUMENT", str(exc))
        finally:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)

    return router
