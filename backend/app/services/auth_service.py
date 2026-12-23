"""Authentication service: registration, login and token issuance."""

from __future__ import annotations

from typing import Any

from app.core.config import Settings
from app.core.exceptions import ConflictError, ForbiddenError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.models.enums import UserRole
from app.repositories.users import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest
from app.utils.serialization import public_user
from app.utils.time import utcnow
from app.utils.validators import normalize_email


class AuthService:
    def __init__(self, db: Any, settings: Settings) -> None:
        self.users = UserRepository(db)
        self.settings = settings

    def _issue_token(self, user: dict[str, Any]) -> dict[str, Any]:
        token, expires_in = create_access_token(user["id"], self.settings, extra_claims={"role": user.get("role", "citizen")})
        safe_user = public_user(user)
        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": expires_in,
            "user": safe_user,
        }

    async def register(self, payload: RegisterRequest) -> dict[str, Any]:
        email = normalize_email(str(payload.email))
        if await self.users.exists_by_email(email):
            raise ConflictError(
                "An account with this email already exists", "email_already_registered"
            )

        now = utcnow()
        user_doc: dict[str, Any] = {
            "email": email,
            "full_name": payload.full_name.strip(),
            "phone": payload.phone,
            "password_hash": hash_password(payload.password),
            "role": UserRole.citizen.value,
            "date_of_birth": None,
            "gender": None,
            "state": None,
            "district": None,
            "category": None,
            "annual_income": None,
            "occupation": None,
            "is_student": None,
            "is_farmer": None,
            "disability_percentage": None,
            "is_active": True,
            "created_at": now,
            "updated_at": now,
        }
        # Handle a race between exists_by_email and insert when the unique
        # index fires.
        try:
            created = await self.users.create(user_doc)
        except Exception as exc:  # pragma: no cover - depends on live Mongo
            if "duplicate key" in str(exc).lower() or exc.__class__.__name__ == "DuplicateKeyError":
                raise ConflictError(
                    "An account with this email already exists", "email_already_registered"
                ) from exc
            raise
        return self._issue_token(created)

    async def login(self, payload: LoginRequest) -> dict[str, Any]:
        user = await self.users.find_by_email(str(payload.email))
        if user is None or not verify_password(payload.password, user.get("password_hash", "")):
            raise UnauthorizedError("Invalid email or password", "invalid_credentials")
        if not user.get("is_active", True):
            raise ForbiddenError("This account has been deactivated", "account_inactive")
        return self._issue_token(user)
