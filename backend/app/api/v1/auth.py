"""Authentication endpoints backed by Supabase Auth."""

from __future__ import annotations

from typing import Annotated

from app.core.deps import (
    AuthAdapterDep,
    CurrentUser,
    DbDep,
    SettingsDep,
    bearer_scheme,
)
from app.core.rate_limit import auth_rate_limit, default_rate_limit
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.common import MessageResponse
from app.schemas.user import UserOut
from app.services.auth_service import AuthService
from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new citizen account via Supabase Auth",
    dependencies=[Depends(auth_rate_limit)],
)
async def register(
    payload: RegisterRequest,
    db: DbDep,
    settings: SettingsDep,
    auth_adapter: AuthAdapterDep,
) -> dict:
    return await AuthService(db, settings, auth_adapter).register(payload)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Log in via Supabase Auth and obtain an access token",
    dependencies=[Depends(auth_rate_limit)],
)
async def login(
    payload: LoginRequest,
    db: DbDep,
    settings: SettingsDep,
    auth_adapter: AuthAdapterDep,
) -> dict:
    return await AuthService(db, settings, auth_adapter).login(payload)


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Log out the current Supabase Auth session",
    dependencies=[Depends(default_rate_limit)],
)
async def logout(
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
    auth_adapter: AuthAdapterDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)] = None,
) -> dict:
    token = credentials.credentials if credentials else ""
    return await AuthService(db, settings, auth_adapter).logout(token)


@router.get(
    "/me",
    response_model=UserOut,
    summary="Get the authenticated user",
    dependencies=[Depends(default_rate_limit)],
)
async def me(current_user: CurrentUser) -> dict:
    return current_user
