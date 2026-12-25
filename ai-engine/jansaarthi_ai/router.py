"""FastAPI-compatible router for the JANSAARTHI-AI intelligence layer.

Designed for clean mounting by Laptop 2 (24501A05B6) without rewriting backend APIs.
"""

import shutil
import tempfile
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel, Field

from backend.eligibility.models import SupportingDocument, UserProfile
from jansaarthi_ai.ingestion import UnsupportedDocumentError
from jansaarthi_ai.schemas import (
    ExplanationMode,
    LanguageCode,
    RAGQueryRequest,
    VoiceQueryRequest,
)
from jansaarthi_ai.service import JanSaarthiAIService


class ContradictionRequest(BaseModel):
    document_ids: list[str] = Field(min_length=2)


class EligibilitySimulateRequest(BaseModel):
    scheme_id: str
    profile: UserProfile
    documents: list[SupportingDocument] | None = None
    language: LanguageCode = LanguageCode.EN
    explanation_mode: ExplanationMode = ExplanationMode.SIMPLE


class CopilotRequest(BaseModel):
    scheme_id: str
    profile: UserProfile
    documents: list[SupportingDocument] = Field(default_factory=list)
    approved_fields: list[str] = Field(default_factory=list)
    draft_overrides: dict[str, Any] = Field(default_factory=dict)


class ConsistencyRequest(BaseModel):
    profile: UserProfile
    documents: list[SupportingDocument] = Field(default_factory=list)
    expected_fields: list[str] = Field(default_factory=list)


class SchemeCompareAIRequest(BaseModel):
    scheme_ids: list[str] = Field(min_length=2)
    profile: UserProfile | None = None


def create_ai_router(
    service: JanSaarthiAIService | None = None,
    prefix: str = "/api/ai",
) -> APIRouter:
    ai_service = service or JanSaarthiAIService()
    router = APIRouter(prefix=prefix, tags=["ai-intelligence"])

    @router.get("/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "vector_count": ai_service.vector_store.count(),
            "config": ai_service.config.safe_summary(),
        }

    @router.post("/ingest")
    async def ingest(
        file: Annotated[UploadFile, File(...)],
        document_id: Annotated[str | None, Form()] = None,
        document_type: Annotated[str | None, Form()] = None,
        scheme_id: Annotated[str | None, Form()] = None,
        version: Annotated[str | None, Form()] = None,
        source_url: Annotated[str | None, Form()] = None,
        user_consent: Annotated[bool, Form()] = False,
    ) -> dict[str, Any]:
        suffix = Path(file.filename or "upload.pdf").suffix
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            shutil.copyfileobj(file.file, tmp)
            tmp_path = Path(tmp.name)
        try:
            processed, indexed = ai_service.ingest_and_index_file(
                file_path=tmp_path,
                document_id=document_id,
                declared_type=document_type,
                scheme_id=scheme_id,
                version=version,
                source_url=source_url,
                user_consent=user_consent,
            )
            return {
                "document_id": processed.metadata.document_id,
                "indexed_chunks": indexed,
                "metadata": processed.metadata.model_dump(mode="json"),
                "warnings": processed.warnings,
            }
        except PermissionError as exc:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
        except UnsupportedDocumentError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
        finally:
            tmp_path.unlink(missing_ok=True)

    @router.post("/documents/{document_id}/intelligence")
    def document_intelligence(document_id: str) -> dict[str, Any]:
        try:
            return ai_service.analyze_document(document_id).model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    @router.post("/chat")
    def rag_chat(payload: RAGQueryRequest) -> dict[str, Any]:
        return ai_service.ask(payload).model_dump(mode="json")

    @router.post("/voice")
    def voice_chat(payload: VoiceQueryRequest) -> dict[str, Any]:
        try:
            return ai_service.ask_voice(payload).model_dump(mode="json")
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    @router.post("/contradictions")
    def contradictions(payload: ContradictionRequest) -> dict[str, Any]:
        try:
            return ai_service.detect_contradictions(payload.document_ids).model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    @router.post("/eligibility/simulate")
    def simulate_eligibility(payload: EligibilitySimulateRequest) -> dict[str, Any]:
        try:
            return ai_service.simulate_eligibility(
                profile=payload.profile,
                scheme_id=payload.scheme_id,
                documents=payload.documents,
                language=payload.language,
                explanation_mode=payload.explanation_mode,
            ).model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    @router.post("/copilot/form-draft")
    def copilot_form_draft(payload: CopilotRequest) -> dict[str, Any]:
        try:
            return ai_service.copilot_form_draft(
                scheme_id=payload.scheme_id,
                profile=payload.profile,
                documents=payload.documents,
                approved_fields=set(payload.approved_fields),
                draft_overrides=payload.draft_overrides,
            ).model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    @router.post("/documents/consistency")
    def document_consistency(payload: ConsistencyRequest) -> dict[str, Any]:
        return ai_service.check_document_consistency(
            profile=payload.profile,
            documents=payload.documents,
            expected_fields=payload.expected_fields or None,
        ).model_dump(mode="json")

    @router.post("/schemes/compare")
    def compare_schemes(payload: SchemeCompareAIRequest) -> dict[str, Any]:
        try:
            return ai_service.compare_schemes(
                scheme_ids=payload.scheme_ids,
                user_profile=payload.profile,
            ).model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return router
