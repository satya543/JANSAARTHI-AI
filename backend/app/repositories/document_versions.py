"""Document version history repository (Supabase/PostgreSQL)."""

from __future__ import annotations

from typing import Any

from app.integrations.supabase.gateway import DESCENDING
from app.repositories.base import BaseRepository
from app.utils.validators import parse_uuid


class DocumentVersionRepository(BaseRepository):
    table_name = "document_versions"

    async def create(self, version: dict[str, Any]) -> dict[str, Any]:
        return await self._insert(version)

    async def next_version_number(self, document_id: str) -> int:
        rows = await self._find_many(
            {"document_id": parse_uuid(document_id, "document_id")},
            sort=[("version_number", DESCENDING)],
            skip=0,
            limit=1,
        )
        return int(rows[0]["version_number"]) + 1 if rows else 1

    async def list_by_document(
        self, user_id: str, document_id: str, *, limit: int = 50
    ) -> list[dict[str, Any]]:
        return await self._find_many(
            {
                "user_id": parse_uuid(user_id, "user_id"),
                "document_id": parse_uuid(document_id, "document_id"),
            },
            sort=[("version_number", DESCENDING)],
            skip=0,
            limit=limit,
        )

    async def list_by_user(self, user_id: str, *, limit: int = 50) -> list[dict[str, Any]]:
        return await self._find_many(
            {"user_id": parse_uuid(user_id, "user_id")},
            sort=[("created_at", DESCENDING)],
            skip=0,
            limit=limit,
        )
