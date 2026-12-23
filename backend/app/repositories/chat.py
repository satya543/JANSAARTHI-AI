"""Chat session and message repositories."""

from __future__ import annotations

from typing import Any

from pymongo import ASCENDING, DESCENDING

from app.repositories.base import BaseRepository
from app.utils.time import utcnow
from app.utils.validators import parse_object_id


class ChatSessionRepository(BaseRepository):
    collection_name = "chat_sessions"

    async def create(self, session: dict[str, Any]) -> dict[str, Any]:
        return await self._insert(session)

    async def find_by_id(self, session_id: str) -> dict[str, Any] | None:
        return await self._find_one({"_id": parse_object_id(session_id, "session_id")})

    async def list_by_user(
        self, user_id: str, *, skip: int = 0, limit: int = 20
    ) -> tuple[list[dict[str, Any]], int]:
        query = {"user_id": parse_object_id(user_id, "user_id")}
        total = await self.collection.count_documents(query)
        docs = await self._find_many(
            query,
            sort=[("updated_at", DESCENDING)],
            skip=skip,
            limit=limit,
        )
        return docs, total

    async def update(self, session_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        payload = dict(updates)
        payload["updated_at"] = utcnow()
        result = await self.collection.update_one(
            {"_id": parse_object_id(session_id, "session_id")}, {"$set": payload}
        )
        if result.matched_count == 0:
            return None
        return await self.find_by_id(session_id)


class ChatMessageRepository(BaseRepository):
    collection_name = "chat_messages"

    async def create(self, message: dict[str, Any]) -> dict[str, Any]:
        return await self._insert(message)

    async def list_by_session(
        self, session_id: str, *, skip: int = 0, limit: int = 100
    ) -> tuple[list[dict[str, Any]], int]:
        query = {"session_id": parse_object_id(session_id, "session_id")}
        total = await self.collection.count_documents(query)
        docs = await self._find_many(
            query,
            sort=[("created_at", ASCENDING), ("_id", ASCENDING)],
            skip=skip,
            limit=limit,
        )
        return docs, total

    async def recent_by_session(self, session_id: str, *, limit: int = 10) -> list[dict[str, Any]]:
        docs = await self._find_many(
            {"session_id": parse_object_id(session_id, "session_id")},
            sort=[("created_at", DESCENDING), ("_id", DESCENDING)],
            skip=0,
            limit=limit,
        )
        docs.reverse()
        return docs

    async def count_by_session(self, session_id: str) -> int:
        return await self.collection.count_documents(
            {"session_id": parse_object_id(session_id, "session_id")}
        )
