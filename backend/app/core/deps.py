"""Shared FastAPI dependencies (settings, database, current user, AI service)."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import Settings
from app.core.database import get_db
from app.core.exceptions import BadRequestError, ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.models.enums import UserRole
from app.repositories.users import UserRepository
from app.services.ai_client import AIServiceProtocol
from app.utils.serialization import public_user

bearer_scheme = HTTPBearer(
    auto_error=False,
    scheme_name="BearerAuth",
    description="JWT access token returned by /api/v1/auth/login or /register",
)


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


async def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Any, Depends(get_db)],
) -> dict[str, Any]:
    settings = request.app.state.settings
    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or not credentials.credentials
    ):
        raise UnauthorizedError(
            "Authentication credentials were not provided", "not_authenticated"
        )

    payload = decode_access_token(credentials.credentials, settings)
    subject = str(payload.get("sub", ""))
    try:
        user = await UserRepository(db).find_by_id(subject)
    except BadRequestError as exc:
        raise UnauthorizedError("Invalid access token", "invalid_token") from exc

    if user is None:
        raise UnauthorizedError("User account no longer exists", "user_not_found")
    if not user.get("is_active", True):
        raise UnauthorizedError("User account is inactive", "user_inactive")
    return public_user(user)


async def require_admin(current_user: Annotated[dict[str, Any], Depends(get_current_user)]) -> dict[str, Any]:
    if current_user.get("role") != UserRole.admin.value:
        raise ForbiddenError(
            "Administrator privileges are required for this action",
            "insufficient_permissions",
        )
    return current_user


def get_ai_service(request: Request) -> AIServiceProtocol:
    return request.app.state.ai_service


DbDep = Annotated[Any, Depends(get_db)]
CurrentUser = Annotated[dict[str, Any], Depends(get_current_user)]
AdminUser = Annotated[dict[str, Any], Depends(require_admin)]
SettingsDep = Annotated[Settings, Depends(get_app_settings)]
AIServiceDep = Annotated[AIServiceProtocol, Depends(get_ai_service)]
