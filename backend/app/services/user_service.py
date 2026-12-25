"""User profile service."""

from __future__ import annotations

from typing import Any

from app.core.exceptions import BadRequestError, NotFoundError
from app.repositories.users import UserRepository
from app.schemas.user import ProfileUpdateRequest
from app.utils.serialization import public_user


class UserService:
    def __init__(self, db: Any) -> None:
        self.users = UserRepository(db)

    async def get_profile(self, user_id: str) -> dict[str, Any]:
        user = await self.users.find_by_id(user_id)
        if user is None:
            raise NotFoundError("User not found", "user_not_found")
        return public_user(user)

    async def update_profile(
        self, user_id: str, payload: ProfileUpdateRequest
    ) -> dict[str, Any]:
        updates = payload.model_dump(exclude_unset=True, mode="json")
        if not updates:
            raise BadRequestError("No fields provided to update", "empty_update")
        updated = await self.users.update(user_id, updates)
        if updated is None:
            raise NotFoundError("User not found", "user_not_found")
        return public_user(updated)
