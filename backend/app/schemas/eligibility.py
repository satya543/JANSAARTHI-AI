"""Eligibility assessment schemas."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from app.models.enums import EligibilityStatus, Gender, SocialCategory
from app.schemas.common import APIModel, RequestModel
from pydantic import Field, field_validator


class EligibilityProfileOverride(RequestModel):
    date_of_birth: date | None = None
    age: int | None = Field(default=None, ge=0, le=120)
    gender: Gender | None = None
    state: str | None = Field(default=None, max_length=100)
    district: str | None = Field(default=None, max_length=100)
    category: SocialCategory | None = None
    social_category: SocialCategory | None = None
    annual_income: float | None = Field(default=None, ge=0, le=1_000_000_000)
    annual_family_income: float | None = Field(default=None, ge=0, le=1_000_000_000)
    occupation: str | None = Field(default=None, max_length=100)
    education_level: str | None = Field(default=None, max_length=100)
    employment_status: str | None = Field(default=None, max_length=100)
    rural_urban: str | None = Field(default=None, max_length=30)
    is_student: bool | None = None
    is_farmer: bool | None = None
    land_ownership: bool | None = None
    land_holding_acres: float | None = Field(default=None, ge=0, le=10000)
    owns_house: bool | None = None
    disability_status: bool | None = None
    disability_percentage: float | None = Field(default=None, ge=0, le=100)
    marital_status: str | None = Field(default=None, max_length=50)
    beneficiary_categories: list[str] = Field(default_factory=list)

    @field_validator("category", "social_category", "gender", mode="before")
    @classmethod
    def _normalize_enums(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("date_of_birth")
    @classmethod
    def _not_in_future(cls, value: date | None) -> date | None:
        if value is not None and value > date.today():
            raise ValueError("date_of_birth cannot be in the future")
        return value


class EligibilityAssessRequest(RequestModel):
    scheme_id: str | None = None
    profile_override: EligibilityProfileOverride | None = None


class AssessmentOut(APIModel):
    id: str
    user_id: str
    scheme_id: str
    scheme_slug: str | None = None
    scheme_name: str
    status: EligibilityStatus
    detail_status: str | None = None
    eligible: bool
    score: float
    matched_criteria: list[str] = Field(default_factory=list)
    unmet_criteria: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    explanation: str | None = None
    source_reference: str | None = None
    evidence_completeness: str | None = None
    scheme_category: str | None = None
    scheme_ministry: str | None = None
    scheme_state: str | None = None
    official_url: str | None = None
    created_at: datetime


class EligibilityAssessResponse(APIModel):
    assessments: list[AssessmentOut]
    total: int
    eligible_count: int
    data_completeness: dict[str, Any] | None = None
