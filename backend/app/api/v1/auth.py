"""Authentication endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.core.deps import CurrentUser, DbDep, SettingsDep
from app.core.rate_limit import auth_rate_limit, default_rate_limit
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserOut
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new citizen account",
    dependencies=[Depends(auth_rate_limit)],
)
async def register(payload: RegisterRequest, db: DbDep, settings: SettingsDep) -> dict:
    return await AuthService(db, settings).register(payload)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Log in and obtain a JWT access token",
    dependencies=[Depends(auth_rate_limit)],
)
async def login(payload: LoginRequest, db: DbDep, settings: SettingsDep) -> dict:
    return await AuthService(db, settings).login(payload)


@router.get(
    "/me",
    response_model=UserOut,
    summary="Get the authenticated user",
    dependencies=[Depends(default_rate_limit)],
)
async def me(current_user: CurrentUser) -> dict:
    return current_user
