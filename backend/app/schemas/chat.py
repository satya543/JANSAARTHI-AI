"""Chat schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from app.schemas.common import APIModel, RequestModel
from pydantic import Field, field_validator


class ChatQueryRequest(RequestModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: str | None = None
    language: str = Field(default="en", min_length=2, max_length=16)
    scheme_id: str | None = Field(default=None, max_length=100)

    @field_validator("message", mode="before")
    @classmethod
    def _strip_message(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class ChatQueryResponse(APIModel):
    session_id: str
    user_message_id: str
    assistant_message_id: str
    reply: str
    language: str
    provider: Literal["ai", "fallback"] = "ai"
    suggestions: list[str] = Field(default_factory=list)
    citations: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime


class ChatSessionOut(APIModel):
    id: str
    title: str
    language: str | None = "en"
    last_message: str | None = None
    message_count: int = 0
    created_at: datetime
    updated_at: datetime


class ChatMessageOut(APIModel):
    id: str
    session_id: str
    role: str
    content: str
    language: str | None = None
    provider: str | None = None
    citations: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime


class ChatHistoryResponse(APIModel):
    session_id: str | None = None
    sessions: list[ChatSessionOut] = Field(default_factory=list)
    messages: list[ChatMessageOut] = Field(default_factory=list)
    total: int = 0
    page: int = 1
    page_size: int = 20
    pages: int = 0
