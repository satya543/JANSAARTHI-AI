"""Document upload, management, versioning, signed download and AI endpoints."""

from __future__ import annotations

from typing import Annotated

from app.core.deps import AIServiceDep, CurrentUser, DbDep, SettingsDep, StorageDep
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
    DocumentCompareRequest,
    DocumentDownloadResponse,
    DocumentOut,
    DocumentProcessRequest,
    DocumentProcessResponse,
    DocumentStatusResponse,
    DocumentVersionOut,
)
from app.services.document_service import DocumentService
from fastapi import APIRouter, Body, File, Form, Query, UploadFile, status

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post(
    "/upload",
    response_model=DocumentOut,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a private document (PDF, JPEG, PNG, or DOCX)",
)
async def upload_document(
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
    storage: StorageDep,
    file: Annotated[UploadFile, File(..., description="Document file (PDF, JPEG, PNG, or DOCX)")],
    document_type: Annotated[DocumentType, Form()] = DocumentType.other,
) -> dict:
    service = DocumentService(db, settings, storage)
    return await service.upload(current_user["id"], file, document_type)


@router.get("/", response_model=Page[DocumentOut], summary="List my uploaded documents")
async def list_documents(
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
    storage: StorageDep,
    document_type: Annotated[DocumentType | None, Query()] = None,
    status_filter: Annotated[DocumentStatus | None, Query(alias="status")] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict:
    service = DocumentService(db, settings, storage)
    return await service.list_documents(
        current_user["id"],
        document_type=document_type.value if document_type else None,
        status=status_filter.value if status_filter else None,
        page=page,
        page_size=page_size,
    )


@router.post(
    "/compare",
    summary="Compare two or more owned documents via the AI engine",
)
async def compare_documents(
    payload: DocumentCompareRequest,
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
    storage: StorageDep,
    ai_service: AIServiceDep,
) -> dict:
    return await DocumentService(db, settings, storage).compare_documents(
        current_user["id"], payload.document_ids, ai_service
    )


@router.get("/{document_id}", response_model=DocumentOut, summary="Get a document's metadata")
async def get_document(
    document_id: str,
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
    storage: StorageDep,
) -> dict:
    return await DocumentService(db, settings, storage).get_document(
        current_user["id"], document_id
    )


@router.get(
    "/{document_id}/download",
    response_model=DocumentDownloadResponse,
    summary="Generate a short-lived signed download URL for an owned document",
)
async def get_document_download_url(
    document_id: str,
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
    storage: StorageDep,
    expires_in: int | None = Query(default=None, ge=30, le=3600),
) -> dict:
    return await DocumentService(db, settings, storage).get_download_url(
        current_user["id"], document_id, expires_in=expires_in
    )


@router.get(
    "/{document_id}/status",
    response_model=DocumentStatusResponse,
    summary="Check processing status of an owned document",
)
async def get_document_status(
    document_id: str,
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
    storage: StorageDep,
) -> dict:
    return await DocumentService(db, settings, storage).get_status(
        current_user["id"], document_id
    )


@router.get(
    "/{document_id}/versions",
    response_model=list[DocumentVersionOut],
    summary="Get version history for an owned document",
)
async def list_document_versions(
    document_id: str,
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
    storage: StorageDep,
) -> list[dict]:
    return await DocumentService(db, settings, storage).list_versions(
        current_user["id"], document_id
    )


@router.put(
    "/{document_id}/replace",
    response_model=DocumentOut,
    summary="Replace an owned document while preserving version history",
)
async def replace_document(
    document_id: str,
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
    storage: StorageDep,
    file: Annotated[UploadFile, File(..., description="Replacement document file (PDF, JPEG, or PNG)")],
    document_type: Annotated[DocumentType, Form()] = DocumentType.other,
    change_note: str | None = Form(default=None),
) -> dict:
    return await DocumentService(db, settings, storage).replace_document(
        current_user["id"],
        document_id,
        file,
        document_type,
        change_note=change_note,
    )


@router.delete("/{document_id}", response_model=MessageResponse, summary="Delete a document")
async def delete_document(
    document_id: str,
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
    storage: StorageDep,
) -> dict:
    await DocumentService(db, settings, storage).delete_document(
        current_user["id"], document_id
    )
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
    storage: StorageDep,
    ai_service: AIServiceDep,
    payload: Annotated[DocumentProcessRequest | None, Body()] = None,
) -> dict:
    language = payload.language if payload else "en"
    return await DocumentService(db, settings, storage).process_document(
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
    storage: StorageDep,
    ai_service: AIServiceDep,
) -> dict:
    return await DocumentService(db, settings, storage).ask_question(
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
    storage: StorageDep,
    ai_service: AIServiceDep,
    payload: Annotated[SummarizeDocumentRequest | None, Body()] = None,
) -> dict:
    request_payload = payload or SummarizeDocumentRequest()
    return await DocumentService(db, settings, storage).summarize_document(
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
    storage: StorageDep,
    ai_service: AIServiceDep,
) -> dict:
    return await DocumentService(db, settings, storage).explain_document(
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
    storage: StorageDep,
    ai_service: AIServiceDep,
    payload: Annotated[ExtractDocumentRequest | None, Body()] = None,
) -> dict:
    request_payload = payload or ExtractDocumentRequest()
    return await DocumentService(db, settings, storage).extract_document(
        current_user["id"], document_id, request_payload, ai_service
    )
