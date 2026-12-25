"""Backend-compatible FastAPI router matching 24501A05B6's AIServiceProtocol."""

from __future__ import annotations

import base64
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from ai_engine.intelligence.extractor_intelligence import extract_notification_intelligence
from ai_engine.models.schemas import (
    AnalyzeDocumentRequest,
    ChatRequest,
    DraftLetterRequest,
    LanguageCode,
)
from ai_engine.processing.extractor import UnsupportedFileError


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
    max_length: Optional[int] = None


class Base64ExplainPayload(Base64DocumentPayload):
    target_language: str = "en"
    reading_level: str = "simple"


class Base64ExtractPayload(Base64DocumentPayload):
    fields: List[str] = Field(default_factory=list)


class BackendComparePayload(BaseModel):
    document_ids: List[str] = Field(..., min_length=2)


class BackendDraftLetterPayload(BaseModel):
    scheme_name: str = Field(..., min_length=1)
    applicant_name: str = "[APPLICANT NAME]"
    applicant_address: str = "[APPLICANT ADDRESS]"
    document_id: Optional[str] = None
    language: str = "en"
    extra_details: Dict[str, str] = Field(default_factory=dict)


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


def _err(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"success": False, "error": {"code": code, "message": message}},
    )


def create_backend_compat_router() -> APIRouter:
    """Create router matching backend/app/services/ai_client.py endpoints."""
    router = APIRouter(tags=["backend-compat"])

    @router.post("/documents/process")
    def process_document(req: Base64DocumentPayload, request: Request):
        ai_service = request.app.state.ai_service
        try:
            tmp_path = _decode_to_temp_file(req.filename, req.content_base64)
        except Exception as exc:
            return _err(400, "INVALID_BASE64", f"Invalid base64 document payload: {exc}")

        try:
            doc = ai_service.process_and_index_document(
                file_path=str(tmp_path),
                document_id=req.document_id,
                user_consent=req.user_consent,
            )
            analysis = ai_service.analyze_document(
                AnalyzeDocumentRequest(
                    documentId=req.document_id,
                    userConsent=req.user_consent,
                    targetLanguage=_to_lang(req.language),
                )
            )
            return {
                "document_type": doc.metadata.document_type.value,
                "extracted_data": analysis.extractedFields,
                "summary": analysis.summary,
                "confidence": 0.9,
                "provider": "jansaarthi-ai-engine",
            }
        except PermissionError as exc:
            return _err(403, "CONSENT_REQUIRED", str(exc))
        except UnsupportedFileError as exc:
            return _err(400, "INVALID_FILE", str(exc))
        finally:
            tmp_path.unlink(missing_ok=True)

    @router.post("/documents/qa")
    def document_qa(req: Base64QuestionPayload, request: Request):
        ai_service = request.app.state.ai_service
        try:
            tmp_path = _decode_to_temp_file(req.filename, req.content_base64)
        except Exception as exc:
            return _err(400, "INVALID_BASE64", f"Invalid base64 document payload: {exc}")

        try:
            if req.document_id not in ai_service._documents:
                ai_service.process_and_index_document(
                    file_path=str(tmp_path),
                    document_id=req.document_id,
                    user_consent=req.user_consent,
                )
            resp = ai_service.chat_with_documents(
                ChatRequest(
                    message=req.question,
                    language=_to_lang(req.language),
                    documentId=req.document_id,
                )
            )
            return {
                "answer": resp.reply,
                "language": resp.language.value,
                "sources": [f"{c.source} — {c.snippet}" for c in resp.citations],
                "provider": "jansaarthi-ai-engine",
            }
        except PermissionError as exc:
            return _err(403, "CONSENT_REQUIRED", str(exc))
        except UnsupportedFileError as exc:
            return _err(400, "INVALID_FILE", str(exc))
        finally:
            tmp_path.unlink(missing_ok=True)

    @router.post("/documents/summarize")
    def summarize_document(req: Base64SummarizePayload, request: Request):
        ai_service = request.app.state.ai_service
        try:
            tmp_path = _decode_to_temp_file(req.filename, req.content_base64)
        except Exception as exc:
            return _err(400, "INVALID_BASE64", f"Invalid base64 document payload: {exc}")

        try:
            if req.document_id not in ai_service._documents:
                ai_service.process_and_index_document(
                    file_path=str(tmp_path),
                    document_id=req.document_id,
                    user_consent=req.user_consent,
                )
            doc = ai_service._documents[req.document_id]
            intel = extract_notification_intelligence(doc)
            summary = intel.summary[: req.max_length] if req.max_length else intel.summary
            return {
                "summary": summary,
                "language": _to_lang(req.language).value,
                "provider": "jansaarthi-ai-engine",
            }
        except PermissionError as exc:
            return _err(403, "CONSENT_REQUIRED", str(exc))
        except UnsupportedFileError as exc:
            return _err(400, "INVALID_FILE", str(exc))
        finally:
            tmp_path.unlink(missing_ok=True)

    @router.post("/documents/explain")
    def explain_document(req: Base64ExplainPayload, request: Request):
        ai_service = request.app.state.ai_service
        try:
            tmp_path = _decode_to_temp_file(req.filename, req.content_base64)
        except Exception as exc:
            return _err(400, "INVALID_BASE64", f"Invalid base64 document payload: {exc}")

        try:
            if req.document_id not in ai_service._documents:
                ai_service.process_and_index_document(
                    file_path=str(tmp_path),
                    document_id=req.document_id,
                    user_consent=req.user_consent,
                )
            doc = ai_service._documents[req.document_id]
            intel = extract_notification_intelligence(doc)
            explanation = (
                intel.citizen_friendly_summary
                if req.reading_level == "simple"
                else intel.summary
            )
            return {
                "explanation": explanation,
                "target_language": _to_lang(req.target_language).value,
                "provider": "jansaarthi-ai-engine",
            }
        except PermissionError as exc:
            return _err(403, "CONSENT_REQUIRED", str(exc))
        except UnsupportedFileError as exc:
            return _err(400, "INVALID_FILE", str(exc))
        finally:
            tmp_path.unlink(missing_ok=True)

    @router.post("/documents/extract")
    def extract_document_fields(req: Base64ExtractPayload, request: Request):
        ai_service = request.app.state.ai_service
        try:
            tmp_path = _decode_to_temp_file(req.filename, req.content_base64)
        except Exception as exc:
            return _err(400, "INVALID_BASE64", f"Invalid base64 document payload: {exc}")

        try:
            if req.document_id not in ai_service._documents:
                ai_service.process_and_index_document(
                    file_path=str(tmp_path),
                    document_id=req.document_id,
                    user_consent=req.user_consent,
                )
            analysis = ai_service.analyze_document(
                AnalyzeDocumentRequest(
                    documentId=req.document_id,
                    userConsent=req.user_consent,
                )
            )
            extracted = analysis.extractedFields
            missing = [f for f in req.fields if f not in extracted]
            return {
                "extracted_data": extracted,
                "missing_fields": missing,
                "provider": "jansaarthi-ai-engine",
            }
        except PermissionError as exc:
            return _err(403, "CONSENT_REQUIRED", str(exc))
        except UnsupportedFileError as exc:
            return _err(400, "INVALID_FILE", str(exc))
        finally:
            tmp_path.unlink(missing_ok=True)

    return router
