"""Application tracking schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.models.enums import ApplicationStatus
from app.schemas.common import APIModel, RequestModel
from pydantic import Field, field_validator


class ApplicationCreateRequest(RequestModel):
    scheme_id: str = Field(min_length=1, max_length=100)
    documents: list[str] = Field(default_factory=list, max_length=20)
    form_data: dict[str, Any] = Field(default_factory=dict)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("notes", mode="before")
    @classmethod
    def _strip_notes(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class ApplicationUpdateRequest(RequestModel):
    status: ApplicationStatus | None = None
    notes: str | None = Field(default=None, max_length=2000)
    form_data: dict[str, Any] | None = None
    documents: list[str] | None = Field(default=None, max_length=20)

    @field_validator("notes", mode="before")
    @classmethod
    def _strip_notes(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class ApplicationOut(APIModel):
    id: str
    application_number: str
    user_id: str
    scheme_id: str
    scheme_name: str
    status: ApplicationStatus
    documents: list[str] = Field(default_factory=list)
    form_data: dict[str, Any] = Field(default_factory=dict)
    notes: str | None = None
    submitted_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class ApplicationHistoryOut(APIModel):
    id: str
    application_id: str
    user_id: str
    action: str
    from_status: str | None = None
    to_status: str | None = None
    note: str | None = None
    changed_by: str
    created_at: datetime
