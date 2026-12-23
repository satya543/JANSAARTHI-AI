"""Base repository wrapping a MongoDB collection."""

from __future__ import annotations

from typing import Any

from bson import ObjectId

from app.utils.serialization import serialize_mongo


class BaseRepository:
    collection_name: str = ""

    def __init__(self, db: Any) -> None:
        self.db = db
        self.collection = db[self.collection_name]

    async def _insert(self, document: dict[str, Any]) -> dict[str, Any]:
        doc = dict(document)
        doc.setdefault("_id", ObjectId())
        await self.collection.insert_one(doc)
        return serialize_mongo(doc)

    async def _find_one(self, query: dict[str, Any]) -> dict[str, Any] | None:
        doc = await self.collection.find_one(query)
        return serialize_mongo(doc) if doc else None

    async def _find_many(
        self,
        query: dict[str, Any],
        *,
        sort: list[tuple[str, int]] | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        cursor = self.collection.find(query)
        if sort:
            for field_name, direction in sort:
                cursor = cursor.sort(field_name, direction)
        cursor = cursor.skip(skip).limit(limit)
        docs = await cursor.to_list(length=limit)
        return [serialize_mongo(doc) for doc in docs]
