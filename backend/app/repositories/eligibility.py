"""Eligibility assessment repository."""

from __future__ import annotations

from typing import Any

from app.integrations.supabase.gateway import DESCENDING
from app.repositories.base import BaseRepository
from app.utils.validators import parse_uuid


class EligibilityRepository(BaseRepository):
    table_name = "eligibility_assessments"

    async def create(self, assessment: dict[str, Any]) -> dict[str, Any]:
        return await self._insert(assessment)

    async def create_many(self, assessments: list[dict[str, Any]]) -> list[dict[str, Any]]:
        created: list[dict[str, Any]] = []
        for assessment in assessments:
            created.append(await self._insert(assessment))
        return created

    async def find_by_id(self, assessment_id: str) -> dict[str, Any] | None:
        return await self._find_one({"id": parse_uuid(assessment_id, "assessment_id")})

    async def list_by_user(
        self,
        user_id: str,
        *,
        scheme_id: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[dict[str, Any]], int]:
        query: dict[str, Any] = {"user_id": parse_uuid(user_id, "user_id")}
        if scheme_id:
            query["scheme_id"] = parse_uuid(scheme_id, "scheme_id")
        total = await self.collection.count_documents(query)
        docs = await self._find_many(
            query,
            sort=[("created_at", DESCENDING)],
            skip=skip,
            limit=limit,
        )
        return docs, total
