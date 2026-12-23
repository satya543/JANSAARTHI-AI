"""Scheme repository."""

from __future__ import annotations

import re
from typing import Any

from pymongo import ASCENDING

from app.repositories.base import BaseRepository
from app.utils.validators import is_valid_object_id, parse_object_id


class SchemeRepository(BaseRepository):
    collection_name = "schemes"

    async def create(self, scheme: dict[str, Any]) -> dict[str, Any]:
        return await self._insert(scheme)

    async def insert_many(self, schemes: list[dict[str, Any]]) -> int:
        if not schemes:
            return 0
        result = await self.collection.insert_many([dict(scheme) for scheme in schemes])
        return len(result.inserted_ids)

    async def find_by_id(self, scheme_id: str) -> dict[str, Any] | None:
        return await self._find_one({"_id": parse_object_id(scheme_id, "scheme_id")})

    async def find_by_slug(self, slug: str) -> dict[str, Any] | None:
        return await self._find_one({"slug": slug.strip().lower()})

    async def find_by_identifier(self, identifier: str) -> dict[str, Any] | None:
        """Look up a scheme by ObjectId or slug."""
        if is_valid_object_id(identifier):
            return await self.find_by_id(identifier)
        return await self.find_by_slug(identifier)

    async def list(
        self,
        *,
        search: str | None = None,
        category: str | None = None,
        state: str | None = None,
        active_only: bool = True,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[dict[str, Any]], int]:
        conditions: list[dict[str, Any]] = []
        if active_only:
            conditions.append({"is_active": True})
        if category:
            conditions.append(
                {"category": {"$regex": f"^{re.escape(category.strip())}$", "$options": "i"}}
            )
        if state:
            escaped_state = re.escape(state.strip())
            conditions.append(
                {
                    "$or": [
                        {"state": {"$regex": f"^{escaped_state}$", "$options": "i"}},
                        {"state": "all"},
                        {"state": "central"},
                    ]
                }
            )
        if search and search.strip():
            regex = {"$regex": re.escape(search.strip()), "$options": "i"}
            conditions.append(
                {
                    "$or": [
                        {"name": regex},
                        {"description": regex},
                        {"tags": regex},
                        {"category": regex},
                        {"slug": regex},
                    ]
                }
            )
        if not conditions:
            query: dict[str, Any] = {}
        elif len(conditions) == 1:
            query = conditions[0]
        else:
            query = {"$and": conditions}

        total = await self.collection.count_documents(query)
        docs = await self._find_many(
            query,
            sort=[("name", ASCENDING)],
            skip=skip,
            limit=limit,
        )
        return docs, total

    async def count(self, query: dict[str, Any] | None = None) -> int:
        return await self.collection.count_documents(query or {})
