"""Notification schemas."""

from __future__ import annotations

from datetime import datetime

from app.models.enums import NotificationType
from app.schemas.common import APIModel, RequestModel


class NotificationCreateRequest(RequestModel):
    user_id: str | None = None  # admins may target a user; defaults to caller
    title: str
    message: str
    type: NotificationType = NotificationType.info
    category: str = "general"


class NotificationOut(APIModel):
    id: str
    user_id: str
    title: str
    message: str
    type: NotificationType = NotificationType.info
    category: str = "general"
    read: bool = False
    related_entity_type: str | None = None
    related_entity_id: str | None = None
    created_at: datetime
    read_at: datetime | None = None


class ReadAllResponse(APIModel):
    message: str
    updated: int
