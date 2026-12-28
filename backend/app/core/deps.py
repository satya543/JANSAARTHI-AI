"""Shared FastAPI dependencies (settings, database, auth, storage, AI service)."""

from __future__ import annotations

from typing import Annotated, Any

from app.core.config import Settings
from app.core.database import get_db
from app.core.exceptions import BadRequestError, ForbiddenError, UnauthorizedError
from app.core.monitoring import record_authenticated_activity
from app.integrations.supabase.auth import SupabaseAuthAdapter
from app.integrations.supabase.storage import SupabaseStorage
from app.models.enums import UserRole
from app.repositories.users import UserRepository
from app.services.ai_client import AIServiceProtocol
from app.utils.serialization import public_user
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

bearer_scheme = HTTPBearer(
    auto_error=False,
    scheme_name="BearerAuth",
    description="Supabase Auth access token returned by /api/v1/auth/login or /register",
)


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_auth_adapter(request: Request) -> SupabaseAuthAdapter:
    return request.app.state.auth_adapter


def get_storage(request: Request) -> SupabaseStorage:
    return request.app.state.storage


def get_ai_service(request: Request) -> AIServiceProtocol:
    return request.app.state.ai_service


async def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Any, Depends(get_db)],
    auth_adapter: Annotated[SupabaseAuthAdapter, Depends(get_auth_adapter)],
) -> dict[str, Any]:
    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or not credentials.credentials
    ):
        raise UnauthorizedError(
            "Authentication credentials were not provided", "not_authenticated"
        )

    # Verify the Supabase-issued JWT; the subject comes only from the token,
    # never from a request body or header supplied by the frontend.
    payload = auth_adapter.verify_access_token(credentials.credentials)
    subject = str(payload["sub"])
    try:
        user = await UserRepository(db).find_by_id(subject)
    except BadRequestError as exc:
        raise UnauthorizedError("Invalid access token", "invalid_token") from exc

    if user is None:
        raise UnauthorizedError("User account no longer exists", "user_not_found")
    user.setdefault("role", UserRole.citizen.value)
    user.setdefault("is_active", True)
    if not user.get("is_active", True):
        raise UnauthorizedError("User account is inactive", "user_inactive")
    await record_authenticated_activity(db, subject)
    return public_user(user)


async def require_admin(current_user: Annotated[dict[str, Any], Depends(get_current_user)]) -> dict[str, Any]:
    if current_user.get("role") != UserRole.admin.value:
        raise ForbiddenError(
            "Administrator privileges are required for this action",
            "insufficient_permissions",
        )
    return current_user


DbDep = Annotated[Any, Depends(get_db)]
CurrentUser = Annotated[dict[str, Any], Depends(get_current_user)]
AdminUser = Annotated[dict[str, Any], Depends(require_admin)]
SettingsDep = Annotated[Settings, Depends(get_app_settings)]
AuthAdapterDep = Annotated[SupabaseAuthAdapter, Depends(get_auth_adapter)]
StorageDep = Annotated[SupabaseStorage, Depends(get_storage)]
AIServiceDep = Annotated[AIServiceProtocol, Depends(get_ai_service)]
