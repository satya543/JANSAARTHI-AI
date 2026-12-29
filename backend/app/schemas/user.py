"""User / profile schemas."""

from __future__ import annotations

from datetime import date, datetime

from app.models.enums import Gender, SocialCategory, UserRole
from app.schemas.common import APIModel, RequestModel
from pydantic import EmailStr, Field, field_validator

PHONE_PATTERN = r"^[0-9+\-\s]{7,15}$"


class UserOut(APIModel):
    id: str
    email: EmailStr
    full_name: str
    phone: str | None = None
    role: UserRole = UserRole.citizen
    date_of_birth: date | None = None
    gender: Gender | None = None
    state: str | None = None
    district: str | None = None
    category: SocialCategory | None = None
    annual_income: float | None = None
    occupation: str | None = None
    is_student: bool | None = None
    is_farmer: bool | None = None
    disability_percentage: float | None = None
    is_active: bool = True
    created_at: datetime
    updated_at: datetime

    @field_validator("category", "gender", mode="before")
    @classmethod
    def _normalize_enums(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value


class ProfileUpdateRequest(RequestModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=100)
    phone: str | None = Field(default=None, pattern=PHONE_PATTERN)
    date_of_birth: date | None = None
    gender: Gender | None = None
    state: str | None = Field(default=None, max_length=100)
    district: str | None = Field(default=None, max_length=100)
    category: SocialCategory | None = None
    # The canonical Supabase column is INTEGER; accepting a float serialized as
    # 185000.0 causes PostgreSQL 22P02 on profile saves.
    annual_income: int | None = Field(default=None, ge=0, le=1_000_000_000)
    occupation: str | None = Field(default=None, max_length=100)
    is_student: bool | None = None
    is_farmer: bool | None = None
    disability_percentage: float | None = Field(default=None, ge=0, le=100)

    @field_validator("category", "gender", mode="before")
    @classmethod
    def _normalize_update_enums(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("full_name", "state", "district", "occupation", mode="before")
    @classmethod
    def _strip_optional_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("phone", mode="before")
    @classmethod
    def _strip_phone(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("date_of_birth")
    @classmethod
    def _not_in_future(cls, value: date | None) -> date | None:
        if value is not None and value > date.today():
            raise ValueError("date_of_birth cannot be in the future")
        return value
