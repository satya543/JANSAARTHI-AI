"""Document checklist schemas."""

from __future__ import annotations

from datetime import datetime

from app.schemas.common import APIModel, RequestModel
from pydantic import Field


class ChecklistGenerateRequest(RequestModel):
    scheme_id: str = Field(min_length=1, max_length=100)
    application_id: str | None = None


class ChecklistItemUpdateRequest(RequestModel):
    document_type: str = Field(min_length=1, max_length=60)
    status: str = Field(min_length=1, max_length=30)
    document_id: str | None = None


class ChecklistItem(APIModel):
    document_type: str
    name: str
    description: str | None = None
    required: bool = True
    status: str  # "provided" | "missing" | "optional"
    document_id: str | None = None


class ChecklistOut(APIModel):
    id: str
    user_id: str
    scheme_id: str
    scheme_name: str
    application_id: str | None = None
    items: list[ChecklistItem] = Field(default_factory=list)
    completion_percentage: float = 0.0
    created_at: datetime
    updated_at: datetime
