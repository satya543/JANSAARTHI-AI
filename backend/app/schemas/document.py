"""Document schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.models.enums import DocumentStatus, DocumentType
from app.schemas.common import APIModel, RequestModel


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


class DocumentProcessRequest(RequestModel):
    language: str = "en"


class ProcessedDocument(APIModel):
    document_type: str | None = None
    extracted_data: dict[str, Any] = {}
    summary: str | None = None
    confidence: float | None = None
    provider: str | None = None


class DocumentProcessResponse(APIModel):
    document_id: str
    status: DocumentStatus
    ai_metadata: ProcessedDocument
