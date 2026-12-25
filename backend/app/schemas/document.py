"""Document schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.models.enums import DocumentStatus, DocumentType
from app.schemas.common import APIModel, RequestModel
from pydantic import Field


class DocumentOut(APIModel):
    id: str
    user_id: str
    original_filename: str
    content_type: str
    size_bytes: int
    sha256: str
    document_type: DocumentType
    status: DocumentStatus
    ai_metadata: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime


class DocumentDownloadResponse(APIModel):
    document_id: str
    fileName: str
    fileUrl: str
    expires_in: int


class DocumentStatusResponse(APIModel):
    document_id: str
    status: DocumentStatus
    updated_at: datetime
    has_ai_metadata: bool = False


class DocumentVersionOut(APIModel):
    id: str
    document_id: str
    version_number: int
    original_filename: str
    sha256: str
    size_bytes: int
    content_type: str
    change_note: str | None = None
    created_at: datetime


class DocumentCompareRequest(RequestModel):
    document_ids: list[str]


class DocumentProcessRequest(RequestModel):
    language: str = "en"


class ProcessedDocument(APIModel):
    document_type: str | None = None
    extracted_data: dict[str, Any] = Field(default_factory=dict)
    summary: str | None = None
    confidence: float | None = None
    provider: str | None = None


class DocumentProcessResponse(APIModel):
    document_id: str
    status: DocumentStatus
    ai_metadata: ProcessedDocument
