"""FastAPI service exposing JANSAARTHI-AI endpoints aligned with docs/API_CONTRACT.md."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import JSONResponse

from ai_engine.api.backend_compat import create_backend_compat_router
from ai_engine.api.service import AIEngineService
from ai_engine.models.schemas import (
    AnalyzeDocumentRequest,
    ChatRequest,
    ComparisonRequest,
    DraftLetterRequest,
)
from ai_engine.processing.extractor import UnsupportedFileError


def _error_response(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "error": {"code": code, "message": message},
        },
    )


def create_app(service: AIEngineService | None = None) -> FastAPI:
    """Create a FastAPI application wired to an AIEngineService instance."""
    app = FastAPI(
        title="JANSAARTHI-AI Engine",
        version="0.1.0",
        description="Document Intelligence, OCR, and Multilingual RAG Service",
    )
    ai_service = service or AIEngineService()
    app.state.ai_service = ai_service

    @app.get("/api/ai/health")
    def health() -> dict:
        return {
            "status": "ok",
            "vectorCount": ai_service.rag.vector_store.count(),
            "vectorBackend": type(ai_service.rag.vector_store).__name__,
            "llmBackend": type(ai_service.rag.llm).__name__,
        }

    @app.post("/api/ai/ingest")
    async def ingest_document(
        file: Annotated[UploadFile, File(...)],
        documentId: Annotated[str | None, Form()] = None,
        documentType: Annotated[str | None, Form()] = None,
        schemeId: Annotated[str | None, Form()] = None,
        userConsent: Annotated[bool, Form()] = False,
    ):
        suffix = Path(file.filename or "upload.pdf").suffix
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            shutil.copyfileobj(file.file, tmp)
            tmp_path = Path(tmp.name)

        try:
            processed = ai_service.process_and_index_document(
                file_path=str(tmp_path),
                document_id=documentId,
                declared_type=documentType,
                scheme_id=schemeId,
                user_consent=userConsent,
            )
            return {
                "success": True,
                "documentId": processed.metadata.document_id,
                "metadata": processed.metadata.model_dump(mode="json"),
                "warnings": processed.warnings,
            }
        except PermissionError as exc:
            return _error_response(403, "CONSENT_REQUIRED", str(exc))
        except UnsupportedFileError as exc:
            return _error_response(400, "INVALID_FILE", str(exc))
        finally:
            tmp_path.unlink(missing_ok=True)

    @app.post("/api/ai/analyze-document")
    def analyze_document(req: AnalyzeDocumentRequest):
        try:
            res = ai_service.analyze_document(req)
            return res.model_dump(mode="json")
        except PermissionError as exc:
            return _error_response(403, "CONSENT_REQUIRED", str(exc))
        except KeyError as exc:
            return _error_response(404, "DOCUMENT_NOT_FOUND", str(exc))
        except UnsupportedFileError as exc:
            return _error_response(400, "INVALID_FILE", str(exc))

    @app.post("/api/ai/chat")
    def chat(req: ChatRequest):
        res = ai_service.chat_with_documents(req)
        return res.model_dump(mode="json")

    @app.get("/api/ai/history")
    def history():
        records = [r.model_dump(mode="json") for r in ai_service.get_chat_history()]
        return {"conversations": records}

    @app.post("/api/ai/compare")
    def compare(req: ComparisonRequest):
        try:
            res = ai_service.compare_documents_by_id(req.documentIds)
            return res.model_dump(mode="json")
        except KeyError as exc:
            return _error_response(404, "DOCUMENT_NOT_FOUND", str(exc))
        except ValueError as exc:
            return _error_response(400, "VALIDATION_ERROR", str(exc))

    @app.post("/api/ai/draft-letter")
    def draft_letter(req: DraftLetterRequest):
        res = ai_service.draft_application_letter(req)
        return res.model_dump(mode="json")

    app.include_router(create_backend_compat_router(), prefix="/api/ai")

    return app


app = create_app()
