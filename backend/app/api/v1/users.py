"""User profile endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.core.deps import CurrentUser, DbDep
from app.schemas.user import ProfileUpdateRequest, UserOut
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserOut, summary="Get current user profile")
async def get_my_profile(current_user: CurrentUser, db: DbDep) -> dict:
    return await UserService(db).get_profile(current_user["id"])


@router.patch("/me", response_model=UserOut, summary="Update current user profile")
async def update_my_profile(payload: ProfileUpdateRequest, current_user: CurrentUser, db: DbDep) -> dict:
    return await UserService(db).update_profile(current_user["id"], payload)
