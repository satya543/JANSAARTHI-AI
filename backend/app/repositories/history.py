"""Application history repository."""

from __future__ import annotations

from typing import Any

from pymongo import ASCENDING

from app.repositories.base import BaseRepository
from app.utils.validators import parse_object_id


class ApplicationHistoryRepository(BaseRepository):
    collection_name = "application_history"

    async def add(self, entry: dict[str, Any]) -> dict[str, Any]:
        return await self._insert(entry)

    async def list_by_application(self, application_id: str) -> list[dict[str, Any]]:
        return await self._find_many(
            {"application_id": parse_object_id(application_id, "application_id")},
            sort=[("created_at", ASCENDING), ("_id", ASCENDING)],
            skip=0,
            limit=500,
        )

    async def list_by_user(
        self, user_id: str, *, skip: int = 0, limit: int = 20
    ) -> tuple[list[dict[str, Any]], int]:
        query = {"user_id": parse_object_id(user_id, "user_id")}
        total = await self.collection.count_documents(query)
        docs = await self._find_many(
            query,
            sort=[("created_at", ASCENDING)],
            skip=skip,
            limit=limit,
        )
        return docs, total
