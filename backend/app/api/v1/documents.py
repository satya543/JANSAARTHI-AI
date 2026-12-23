"""Document upload, management and AI-powered document endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Body, File, Form, Query, UploadFile, status

from app.core.deps import AIServiceDep, CurrentUser, DbDep, SettingsDep
from app.models.enums import DocumentStatus, DocumentType
from app.schemas.ai import (
    AskDocumentRequest,
    DocumentAnswerResponse,
    DocumentExplanationResponse,
    DocumentExtractionResponse,
    DocumentSummaryResponse,
    ExplainDocumentRequest,
    ExtractDocumentRequest,
    SummarizeDocumentRequest,
)
from app.schemas.common import MessageResponse, Page
from app.schemas.document import (
    DocumentOut,
    DocumentProcessRequest,
    DocumentProcessResponse,
)
from app.services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post(
    "/upload",
    response_model=DocumentOut,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a document (PDF or image)",
)
async def upload_document(
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
    file: UploadFile = File(..., description="Document file (PDF, JPEG, PNG or WebP)"),
    document_type: DocumentType = Form(DocumentType.other),
) -> dict:
    service = DocumentService(db, settings)
    return await service.upload(current_user["id"], file, document_type)


@router.get("/", response_model=Page[DocumentOut], summary="List my uploaded documents")
async def list_documents(
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
    document_type: DocumentType | None = Query(default=None),
    status_filter: DocumentStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict:
    service = DocumentService(db, settings)
    return await service.list_documents(
        current_user["id"],
        document_type=document_type.value if document_type else None,
        status=status_filter.value if status_filter else None,
        page=page,
        page_size=page_size,
    )


@router.get("/{document_id}", response_model=DocumentOut, summary="Get a document's metadata")
async def get_document(
    document_id: str,
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
) -> dict:
    return await DocumentService(db, settings).get_document(current_user["id"], document_id)


@router.delete("/{document_id}", response_model=MessageResponse, summary="Delete a document")
async def delete_document(
    document_id: str,
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
) -> dict:
    await DocumentService(db, settings).delete_document(current_user["id"], document_id)
    return {"message": "Document deleted successfully"}


# ---------------------------------------------------------------------------
# AI integration endpoints (delegated to the AI module via AIServiceProtocol)
# ---------------------------------------------------------------------------


@router.post(
    "/{document_id}/process",
    response_model=DocumentProcessResponse,
    summary="Run AI document processing (OCR + extraction)",
)
async def process_document(
    document_id: str,
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
    ai_service: AIServiceDep,
    payload: DocumentProcessRequest | None = Body(default=None),
) -> dict:
    language = payload.language if payload else "en"
    return await DocumentService(db, settings).process_document(
        current_user["id"], document_id, ai_service, language=language
    )


@router.post(
    "/{document_id}/ask",
    response_model=DocumentAnswerResponse,
    summary="Ask a question about a document",
)
async def ask_document(
    document_id: str,
    payload: AskDocumentRequest,
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
    ai_service: AIServiceDep,
) -> dict:
    return await DocumentService(db, settings).ask_question(
        current_user["id"], document_id, payload, ai_service
    )


@router.post(
    "/{document_id}/summarize",
    response_model=DocumentSummaryResponse,
    summary="Summarize a document",
)
async def summarize_document(
    document_id: str,
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
    ai_service: AIServiceDep,
    payload: SummarizeDocumentRequest | None = Body(default=None),
) -> dict:
    request_payload = payload or SummarizeDocumentRequest()
    return await DocumentService(db, settings).summarize_document(
        current_user["id"], document_id, request_payload, ai_service
    )


@router.post(
    "/{document_id}/explain",
    response_model=DocumentExplanationResponse,
    summary="Explain a document in a target language",
)
async def explain_document(
    document_id: str,
    payload: ExplainDocumentRequest,
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
    ai_service: AIServiceDep,
) -> dict:
    return await DocumentService(db, settings).explain_document(
        current_user["id"], document_id, payload, ai_service
    )


@router.post(
    "/{document_id}/extract",
    response_model=DocumentExtractionResponse,
    summary="Extract structured fields from a document",
)
async def extract_document(
    document_id: str,
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
    ai_service: AIServiceDep,
    payload: ExtractDocumentRequest | None = Body(default=None),
) -> dict:
    request_payload = payload or ExtractDocumentRequest()
    return await DocumentService(db, settings).extract_document(
        current_user["id"], document_id, request_payload, ai_service
    )
