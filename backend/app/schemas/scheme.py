"""Government scheme schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.schemas.common import APIModel
from pydantic import Field, field_validator, model_validator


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
    slug: str = ""
    name: str
    description: str = ""
    category: str = "General"
    ministry: str | None = None
    level: str | None = None
    state: str = "central"
    benefit_summary: str | None = None
    benefits: list[str] = Field(default_factory=list)
    eligibility_criteria: EligibilityCriteria = Field(default_factory=EligibilityCriteria)
    required_documents: list[RequiredDocument] = Field(default_factory=list)
    application_url: str | None = None
    official_url: str | None = None
    source_name: str | None = None
    source_url: str | None = None
    license_attribution: str | None = None
    source_updated_at: datetime | None = None
    missing_fields: list[str] = Field(default_factory=list)
    apply_mode: str | None = None
    deadline: str | None = None
    tags: list[str] = Field(default_factory=list)
    is_active: bool = True
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @model_validator(mode="before")
    @classmethod
    def _map_live_scheme_columns(cls, value: object) -> object:
        # The existing Supabase catalogue stores this column as eligibility_rules.
        # Normalize it at the API boundary so the details page and clients receive it.
        if isinstance(value, dict) and "eligibility_criteria" not in value and "eligibility_rules" in value:
            return {**value, "eligibility_criteria": value.get("eligibility_rules")}
        return value

    @field_validator("slug", "description", mode="before")
    @classmethod
    def _none_to_empty(cls, value: object) -> str:
        return str(value) if value is not None else ""

    @field_validator("category", mode="before")
    @classmethod
    def _none_category(cls, value: object) -> str:
        return str(value) if value else "General"

    @field_validator("state", mode="before")
    @classmethod
    def _none_state(cls, value: object) -> str:
        return str(value) if value else "central"

    @field_validator("benefits", "tags", "missing_fields", mode="before")
    @classmethod
    def _none_list(cls, value: object) -> list[str]:
        if not value:
            return []
        if isinstance(value, list):
            return [str(v) for v in value if v is not None]
        return [str(value)]

    @field_validator("eligibility_criteria", mode="before")
    @classmethod
    def _coerce_criteria(cls, value: object) -> Any:
        if not isinstance(value, dict):
            return {}
        return value

    @field_validator("required_documents", mode="before")
    @classmethod
    def _coerce_docs(cls, value: object) -> list[dict[str, Any]]:
        if not value or not isinstance(value, list):
            return []
        out: list[dict[str, Any]] = []
        for idx, item in enumerate(value):
            if isinstance(item, dict) and item.get("code") and item.get("name"):
                out.append(item)
            elif isinstance(item, str) and item.strip():
                clean = item.strip()
                out.append(
                    {
                        "code": clean[:50].lower().replace(" ", "_") or f"doc_{idx}",
                        "name": clean[:150],
                        "required": True,
                    }
                )
        return out


class SchemeCompareResponse(APIModel):
    schemes: list[SchemeOut]
    count: int
    analysis: dict[str, Any] = Field(default_factory=dict)
