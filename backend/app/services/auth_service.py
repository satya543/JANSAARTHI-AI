"""Authentication service backed by Supabase Auth.

Supabase Auth is the single source of truth for credentials and access tokens.
The ``users`` table stores only citizen profile data keyed by the Supabase Auth
UUID (typically created by the ``handle_new_auth_user`` trigger).
"""

from __future__ import annotations

from typing import Any

from app.core.config import Settings
from app.core.exceptions import ForbiddenError
from app.core.monitoring import USER_REGISTRATIONS_TOTAL, mark_active_user
from app.integrations.supabase.auth import SupabaseAuthAdapter
from app.models.enums import UserRole
from app.repositories.users import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest
from app.utils.serialization import public_user
from app.utils.time import utcnow


class AuthService:
    def __init__(
        self,
        db: Any,
        settings: Settings,
        auth_adapter: SupabaseAuthAdapter | None = None,
    ) -> None:
        self.users = UserRepository(db)
        self.settings = settings
        self.auth = auth_adapter or SupabaseAuthAdapter(settings)

    def _token_response(self, access_token: str, expires_in: int, user: dict[str, Any]) -> dict[str, Any]:
        mark_active_user(str(user.get("id") or "unknown"))
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": expires_in,
            "user": public_user(user),
        }

    async def register(self, payload: RegisterRequest) -> dict[str, Any]:
        email = str(payload.email).strip().lower()
        result = await self.auth.sign_up(
            email,
            payload.password,
            metadata={"full_name": payload.full_name.strip(), "phone": payload.phone},
        )
        now = utcnow()
        profile = await self.users.find_by_id(result.user_id)
        if profile is None:
            # Trigger may not be installed yet in a fresh/dev Supabase project.
            profile_doc: dict[str, Any] = {
                "id": result.user_id,
                "email": email,
                "full_name": payload.full_name.strip(),
                "phone": payload.phone,
                "created_at": now,
                "updated_at": now,
            }
            if payload.state:
                profile_doc["state"] = payload.state
            if payload.preferred_language:
                profile_doc["preferred_language"] = payload.preferred_language
            try:
                profile = await self.users.create(
                    {
                        **profile_doc,
                        "role": UserRole.citizen.value,
                        "is_active": True,
                    }
                )
            except Exception:  # noqa: BLE001 - live public.profiles omits role/is_active
                profile = await self.users.create(profile_doc)
                profile.setdefault("role", UserRole.citizen.value)
                profile.setdefault("is_active", True)
        else:
            updates: dict[str, Any] = {"updated_at": now}
            if payload.full_name.strip() and profile.get("full_name") != payload.full_name.strip():
                updates["full_name"] = payload.full_name.strip()
            if payload.phone and profile.get("phone") != payload.phone:
                updates["phone"] = payload.phone
            updated = await self.users.update(result.user_id, updates)
            profile = updated or profile
        profile.setdefault("role", UserRole.citizen.value)
        profile.setdefault("is_active", True)
        USER_REGISTRATIONS_TOTAL.inc()
        return self._token_response(result.access_token, result.expires_in, profile)

    async def login(self, payload: LoginRequest) -> dict[str, Any]:
        email = str(payload.email).strip().lower()
        result = await self.auth.sign_in(email, payload.password)
        profile = await self.users.find_by_id(result.user_id)
        if profile is None:
            profile_doc: dict[str, Any] = {
                "id": result.user_id,
                "email": email,
                "full_name": result.user_metadata.get("full_name", email.split("@")[0]),
                "phone": result.user_metadata.get("phone"),
                "created_at": utcnow(),
                "updated_at": utcnow(),
            }
            try:
                profile = await self.users.create(
                    {
                        **profile_doc,
                        "role": UserRole.citizen.value,
                        "is_active": True,
                    }
                )
            except Exception:  # noqa: BLE001 - live public.profiles omits role/is_active
                profile = await self.users.create(profile_doc)
                profile.setdefault("role", UserRole.citizen.value)
                profile.setdefault("is_active", True)
        profile.setdefault("role", UserRole.citizen.value)
        profile.setdefault("is_active", True)
        if not profile.get("is_active", True):
            raise ForbiddenError("This account has been deactivated", "account_inactive")
        return self._token_response(result.access_token, result.expires_in, profile)

    async def register_verified_user(self, payload: RegisterRequest) -> dict[str, Any]:
        """Register and confirm a citizen account without email delivery."""
        email = str(payload.email).strip().lower()
        metadata = {"full_name": payload.full_name.strip(), "phone": payload.phone}
        if hasattr(self.auth, "create_and_confirm_user_via_admin"):
            result = await self.auth.create_and_confirm_user_via_admin(email, payload.password, metadata=metadata)
        else:
            result = await self.auth.sign_up(email, payload.password, metadata=metadata)
        now = utcnow()
        profile = await self.users.find_by_id(result.user_id)
        profile_doc: dict[str, Any] = {
            "id": result.user_id,
            "email": email,
            "full_name": payload.full_name.strip(),
            "phone": payload.phone,
            "created_at": now,
            "updated_at": now,
        }
        if payload.state:
            profile_doc["state"] = payload.state
        if payload.preferred_language:
            profile_doc["preferred_language"] = payload.preferred_language
        if profile is None:
            try:
                profile = await self.users.create({**profile_doc, "role": UserRole.citizen.value, "is_active": True})
            except Exception:  # noqa: BLE001
                profile = await self.users.create(profile_doc)
        else:
            updates = {k: v for k, v in profile_doc.items() if k not in {"id", "created_at"} and v is not None}
            updated = await self.users.update(result.user_id, updates)
            profile = updated or profile
        profile.setdefault("role", UserRole.citizen.value)
        profile.setdefault("is_active", True)
        USER_REGISTRATIONS_TOTAL.inc()
        return self._token_response(result.access_token, result.expires_in, profile)

    async def logout(self, access_token: str) -> dict[str, Any]:
        await self.auth.sign_out(access_token)
        return {"message": "Logged out successfully"}
