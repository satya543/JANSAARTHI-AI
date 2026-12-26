"""Notification service."""

from __future__ import annotations

from typing import Any

from app.core.exceptions import NotFoundError
from app.models.enums import NotificationType
from app.repositories.notifications import NotificationRepository
from app.utils.pagination import build_page
from app.utils.time import utcnow
from app.utils.validators import parse_uuid


def _normalize_notification(doc: dict[str, Any]) -> dict[str, Any]:
    out = dict(doc)
    out.setdefault("message", out.get("body") or "")
    out.setdefault("body", out.get("message") or "")
    is_read = bool(out.get("is_read", out.get("read", False)))
    out["is_read"] = is_read
    out["read"] = is_read
    out.setdefault("type", NotificationType.info.value)
    out.setdefault("category", "general")
    return out


class NotificationService:
    def __init__(self, db: Any) -> None:
        self.notifications = NotificationRepository(db)

    async def create(
        self,
        user_id: str,
        *,
        title: str,
        message: str,
        notification_type: NotificationType | str = NotificationType.info,
        category: str = "general",
        related_entity_type: str | None = None,
        related_entity_id: str | None = None,
    ) -> dict[str, Any]:
        value = (
            notification_type.value
            if isinstance(notification_type, NotificationType)
            else str(notification_type)
        )
        doc = {
            "user_id": parse_uuid(user_id, "user_id"),
            "title": title,
            "body": message,
            "message": message,
            "type": value,
            "category": category,
            "is_read": False,
            "read": False,
            "related_entity_type": related_entity_type,
            "related_entity_id": related_entity_id,
            "created_at": utcnow(),
        }
        created = await self.notifications.create(doc)
        return _normalize_notification(created)

    async def list_notifications(
        self,
        user_id: str,
        *,
        unread_only: bool = False,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        skip = (page - 1) * page_size
        docs, total = await self.notifications.list_by_user(
            user_id, unread_only=unread_only, skip=skip, limit=page_size
        )
        return build_page([_normalize_notification(d) for d in docs], total, page, page_size)

    async def unread_count(self, user_id: str) -> int:
        return await self.notifications.count_unread(user_id)

    async def mark_read(self, user_id: str, notification_id: str) -> dict[str, Any]:
        notification = await self.notifications.find_by_id(notification_id)
        if notification is None or str(notification.get("user_id")) != str(user_id):
            raise NotFoundError("Notification not found", "notification_not_found")
        if notification.get("is_read") or notification.get("read"):
            return _normalize_notification(notification)
        updated = await self.notifications.update(
            notification_id, {"is_read": True, "read": True, "read_at": utcnow()}
        )
        if updated is None:  # pragma: no cover
            raise NotFoundError("Notification not found", "notification_not_found")
        return _normalize_notification(updated)

    async def mark_all_read(self, user_id: str) -> int:
        return await self.notifications.mark_all_read(user_id, utcnow())
