"""Scheme repository."""

from __future__ import annotations

import re
from typing import Any

from app.integrations.supabase.gateway import ASCENDING
from app.repositories.base import BaseRepository
from app.utils.validators import is_valid_uuid, parse_uuid


class SchemeRepository(BaseRepository):
    table_name = "schemes"

    async def create(self, scheme: dict[str, Any]) -> dict[str, Any]:
        return await self._insert(scheme)

    async def insert_many(self, schemes: list[dict[str, Any]]) -> int:
        if not schemes:
            return 0
        result = await self.collection.insert_many([dict(scheme) for scheme in schemes])
        return len(result.inserted_ids)

    async def find_by_id(self, scheme_id: str) -> dict[str, Any] | None:
        return await self._find_one({"id": parse_uuid(scheme_id, "scheme_id")})

    async def find_by_slug(self, slug: str) -> dict[str, Any] | None:
        return await self._find_one({"slug": slug.strip().lower()})

    async def find_by_identifier(self, identifier: str) -> dict[str, Any] | None:
        """Look up a scheme by UUID or slug."""
        if is_valid_uuid(identifier):
            return await self.find_by_id(identifier)
        return await self.find_by_slug(identifier)

    async def list(
        self,
        *,
        search: str | None = None,
        category: str | None = None,
        state: str | None = None,
        level: str | None = None,
        ministry: str | None = None,
        active_only: bool = True,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[dict[str, Any]], int]:
        conditions: list[dict[str, Any]] = []
        # Note: live public.schemes has no `is_active` or `tags` columns; filter strictly on verified columns.
        if category:
            conditions.append(
                {"category": {"$regex": re.escape(category.strip()), "$options": "i"}}
            )
        if level:
            conditions.append(
                {"level": {"$regex": f"^{re.escape(level.strip())}$", "$options": "i"}}
            )
        if ministry:
            conditions.append(
                {"ministry": {"$regex": re.escape(ministry.strip()), "$options": "i"}}
            )
        if state:
            escaped_state = re.escape(state.strip())
            conditions.append(
                {
                    "$or": [
                        {"state": {"$regex": f"^{escaped_state}$", "$options": "i"}},
                        {"state": "all"},
                        {"state": "central"},
                        {"state": "Central"},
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
                        {"benefit_summary": regex},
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
