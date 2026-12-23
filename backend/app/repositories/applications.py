"""Application repository."""

from __future__ import annotations

from typing import Any

from pymongo import DESCENDING

from app.repositories.base import BaseRepository
from app.utils.time import utcnow
from app.utils.validators import parse_object_id


class ApplicationRepository(BaseRepository):
    collection_name = "applications"

    async def create(self, application: dict[str, Any]) -> dict[str, Any]:
        return await self._insert(application)

    async def find_by_id(self, application_id: str) -> dict[str, Any] | None:
        return await self._find_one({"_id": parse_object_id(application_id, "application_id")})

    async def find_by_number(self, application_number: str) -> dict[str, Any] | None:
        return await self._find_one({"application_number": application_number})

    async def list_by_user(
        self,
        user_id: str,
        *,
        status: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[dict[str, Any]], int]:
        query: dict[str, Any] = {"user_id": parse_object_id(user_id, "user_id")}
        if status:
            query["status"] = status
        total = await self.collection.count_documents(query)
        docs = await self._find_many(
            query,
            sort=[("created_at", DESCENDING)],
            skip=skip,
            limit=limit,
        )
        return docs, total

    async def update(
        self, application_id: str, updates: dict[str, Any]
    ) -> dict[str, Any] | None:
        payload = dict(updates)
        payload["updated_at"] = utcnow()
        result = await self.collection.update_one(
            {"_id": parse_object_id(application_id, "application_id")}, {"$set": payload}
        )
        if result.matched_count == 0:
            return None
        return await self.find_by_id(application_id)
