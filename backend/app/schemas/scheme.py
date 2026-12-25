"""Government scheme schemas."""

from __future__ import annotations

from datetime import datetime

from app.schemas.common import APIModel
from pydantic import Field


class RequiredDocument(APIModel):
    code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=150)
    description: str | None = None
    required: bool = True


class EligibilityCriteria(APIModel):
    min_age: int | None = Field(default=None, ge=0, le=120)
    max_age: int | None = Field(default=None, ge=0, le=120)
    genders: list[str] | None = None
    categories: list[str] | None = None
    max_annual_income: float | None = Field(default=None, ge=0)
    occupations: list[str] | None = None
    states: list[str] | None = None
    requires_student: bool | None = None
    requires_farmer: bool | None = None
    min_disability_percentage: float | None = Field(default=None, ge=0, le=100)


class SchemeOut(APIModel):
    id: str
    slug: str
    name: str
    description: str
    category: str
    ministry: str | None = None
    state: str = "central"
    benefits: list[str] = Field(default_factory=list)
    eligibility_criteria: EligibilityCriteria = EligibilityCriteria()
    required_documents: list[RequiredDocument] = Field(default_factory=list)
    application_url: str | None = None
    apply_mode: str | None = None
    deadline: str | None = None
    tags: list[str] = Field(default_factory=list)
    is_active: bool = True
    created_at: datetime
    updated_at: datetime


class SchemeCompareResponse(APIModel):
    schemes: list[SchemeOut]
    count: int
