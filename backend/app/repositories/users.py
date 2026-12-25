"""User profile repository (profiles keyed by Supabase Auth UUID)."""

from __future__ import annotations

from typing import Any

from app.repositories.base import BaseRepository
from app.utils.time import utcnow
from app.utils.validators import normalize_email, parse_uuid


class UserRepository(BaseRepository):
    table_name = "users"

    async def create(self, user: dict[str, Any]) -> dict[str, Any]:
        return await self._insert(user)

    async def find_by_email(self, email: str) -> dict[str, Any] | None:
        return await self._find_one({"email": normalize_email(email)})

    async def find_by_id(self, user_id: str) -> dict[str, Any] | None:
        return await self._find_one({"id": parse_uuid(user_id, "user_id")})

    async def exists_by_email(self, email: str) -> bool:
        doc = await self.collection.find_one(
            {"email": normalize_email(email)}, projection={"id": 1}
        )
        return doc is not None

    async def update(self, user_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        payload = dict(updates)
        payload["updated_at"] = utcnow()
        result = await self.collection.update_one(
            {"id": parse_uuid(user_id, "user_id")}, {"$set": payload}
        )
        if result.matched_count == 0:
            return None
        return await self.find_by_id(user_id)

    async def count(self) -> int:
        return await self.collection.count_documents({})
