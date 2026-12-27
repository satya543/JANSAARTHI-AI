"""Document schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.models.enums import DocumentStatus, DocumentType
from app.schemas.common import APIModel, RequestModel
from pydantic import Field, model_validator


class DocumentOut(APIModel):
    id: str
    user_id: str
    original_filename: str
    content_type: str
    size_bytes: int
    sha256: str = ""
    document_type: DocumentType
    status: DocumentStatus
    ai_metadata: dict[str, Any] | None = None
    extracted_data: dict[str, Any] | None = None
    notes: str | None = None
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="before")
    @classmethod
    def _normalize_live_columns(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        out = dict(data)
        if "original_filename" not in out and "file_name" in out:
            out["original_filename"] = out["file_name"]
        if "content_type" not in out:
            out["content_type"] = out.get("mime_type") or "application/octet-stream"
        if "size_bytes" not in out:
            out["size_bytes"] = int(out.get("file_size_bytes") or 0)
        if "created_at" not in out and "uploaded_at" in out:
            out["created_at"] = out["uploaded_at"]
        if out.get("extracted_data") == {}:
            out["extracted_data"] = None
        return out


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
    original_filename: str = ""
    sha256: str = ""
    size_bytes: int = 0
    content_type: str = "application/octet-stream"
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
