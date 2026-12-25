"""Base repository wrapping a Supabase/PostgreSQL table."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from app.utils.serialization import serialize_record


class BaseRepository:
    table_name: str = ""

    def __init__(self, db: Any) -> None:
        self.db = db
        self.collection = db[self.table_name]

    async def _insert(self, document: dict[str, Any]) -> dict[str, Any]:
        doc = dict(document)
        doc.setdefault("id", str(uuid4()))
        await self.collection.insert_one(doc)
        return serialize_record(doc)

    async def _find_one(self, query: dict[str, Any]) -> dict[str, Any] | None:
        doc = await self.collection.find_one(query)
        return serialize_record(doc) if doc else None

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
                cursor = cursor.order(field_name, desc=direction < 0)
        if skip or limit:
            cursor = cursor.range(skip, skip + max(limit - 1, 0))
        docs = await cursor.to_list(length=limit)
        return [serialize_record(doc) for doc in docs]
