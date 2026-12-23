"""Document checklist repository."""

from __future__ import annotations

from typing import Any

from pymongo import DESCENDING

from app.repositories.base import BaseRepository
from app.utils.validators import parse_object_id


class ChecklistRepository(BaseRepository):
    collection_name = "document_checklists"

    async def create(self, checklist: dict[str, Any]) -> dict[str, Any]:
        return await self._insert(checklist)

    async def find_by_id(self, checklist_id: str) -> dict[str, Any] | None:
        return await self._find_one({"_id": parse_object_id(checklist_id, "checklist_id")})

    async def list_by_user(
        self, user_id: str, *, skip: int = 0, limit: int = 20
    ) -> tuple[list[dict[str, Any]], int]:
        query = {"user_id": parse_object_id(user_id, "user_id")}
        total = await self.collection.count_documents(query)
        docs = await self._find_many(
            query,
            sort=[("created_at", DESCENDING)],
            skip=skip,
            limit=limit,
        )
        return docs, total
