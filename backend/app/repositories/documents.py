"""Document metadata repository."""

from __future__ import annotations

from typing import Any

from pymongo import DESCENDING

from app.repositories.base import BaseRepository
from app.utils.serialization import serialize_mongo
from app.utils.time import utcnow
from app.utils.validators import parse_object_id


class DocumentRepository(BaseRepository):
    collection_name = "documents"

    async def create(self, document: dict[str, Any]) -> dict[str, Any]:
        return await self._insert(document)

    async def find_by_id(self, document_id: str) -> dict[str, Any] | None:
        return await self._find_one({"_id": parse_object_id(document_id, "document_id")})

    async def list_by_user(
        self,
        user_id: str,
        *,
        document_type: str | None = None,
        status: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[dict[str, Any]], int]:
        query: dict[str, Any] = {"user_id": parse_object_id(user_id, "user_id")}
        if document_type:
            query["document_type"] = document_type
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

    async def update(self, document_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        payload = dict(updates)
        payload["updated_at"] = utcnow()
        result = await self.collection.update_one(
            {"_id": parse_object_id(document_id, "document_id")}, {"$set": payload}
        )
        if result.matched_count == 0:
            return None
        return await self.find_by_id(document_id)

    async def delete(self, document_id: str) -> bool:
        result = await self.collection.delete_one(
            {"_id": parse_object_id(document_id, "document_id")}
        )
        return result.deleted_count > 0

    async def count_by_user(self, user_id: str) -> int:
        return await self.collection.count_documents(
            {"user_id": parse_object_id(user_id, "user_id")}
        )
