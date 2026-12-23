"""Notification repository."""

from __future__ import annotations

from typing import Any

from pymongo import DESCENDING

from app.repositories.base import BaseRepository
from app.utils.validators import parse_object_id


class NotificationRepository(BaseRepository):
    collection_name = "notifications"

    async def create(self, notification: dict[str, Any]) -> dict[str, Any]:
        return await self._insert(notification)

    async def find_by_id(self, notification_id: str) -> dict[str, Any] | None:
        return await self._find_one(
            {"_id": parse_object_id(notification_id, "notification_id")}
        )

    async def list_by_user(
        self,
        user_id: str,
        *,
        unread_only: bool = False,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[dict[str, Any]], int]:
        query: dict[str, Any] = {"user_id": parse_object_id(user_id, "user_id")}
        if unread_only:
            query["read"] = False
        total = await self.collection.count_documents(query)
        docs = await self._find_many(
            query,
            sort=[("created_at", DESCENDING)],
            skip=skip,
            limit=limit,
        )
        return docs, total

    async def count_unread(self, user_id: str) -> int:
        return await self.collection.count_documents(
            {"user_id": parse_object_id(user_id, "user_id"), "read": False}
        )

    async def update(
        self, notification_id: str, updates: dict[str, Any]
    ) -> dict[str, Any] | None:
        result = await self.collection.update_one(
            {"_id": parse_object_id(notification_id, "notification_id")},
            {"$set": dict(updates)},
        )
        if result.matched_count == 0:
            return None
        return await self.find_by_id(notification_id)

    async def mark_all_read(self, user_id: str, read_at: Any) -> int:
        result = await self.collection.update_many(
            {"user_id": parse_object_id(user_id, "user_id"), "read": False},
            {"$set": {"read": True, "read_at": read_at}},
        )
        return int(result.modified_count)
