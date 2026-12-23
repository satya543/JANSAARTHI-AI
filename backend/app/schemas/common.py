"""Shared schema base classes."""

from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class APIModel(BaseModel):
    """Base for response models (reads dicts produced by repositories)."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class RequestModel(APIModel):
    """Base for request bodies: unknown fields are rejected."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, extra="forbid")


class MessageResponse(APIModel):
    message: str


class Page(APIModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int
