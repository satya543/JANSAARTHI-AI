"""Smart Application Form Copilot (Phase 7).

Safety invariants:
- NEVER inserts sensitive information without explicit user approval (`approved_fields`).
- NEVER automatically submits any government application (`auto_submitted=False`, `submission_allowed=False`).
- Reuses Laptop 4's deterministic field & consistency validators.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from backend.eligibility.form_validation import ApplicationFormValidator
from backend.eligibility.models import SchemeDefinition, SupportingDocument, UserProfile
from backend.eligibility.validators import get_profile_field, is_value_missing
from jansaarthi_ai.schemas import (
    COPILOT_DISCLAIMER,
    CopilotDraftResponse,
    CopilotFieldSuggestion,
)
from jansaarthi_ai.security import mask_identifier_value

SENSITIVE_FIELD_MARKERS: tuple[str, ...] = (
    "aadhaar",
    "pan",
    "bank",
    "account",
    "ifsc",
    "disability",
    "income",
    "mobile",
    "email",
    "date_of_birth",
    "social_category",
    "bpl",
)

FIELD_EXPLANATIONS: dict[str, str] = {
    "full_name": "Legal full name exactly as printed on your identity proof.",
    "date_of_birth": "Date of birth in YYYY-MM-DD format matching your official ID.",
    "state": "Current residential state or union territory.",
    "district": "Administrative district of residence.",
    "mobile_number": "Active 10-digit Indian mobile number for OTP and status alerts.",
    "email": "Optional/required email address for portal communication.",
    "annual_family_income_inr": "Combined annual family income in INR as shown on your latest income certificate.",
    "owns_agricultural_land": "Whether your family owns cultivable agricultural land.",
    "land_holding_hectares": "Total cultivable land area in hectares from revenue records (RoR/Khatauni).",
    "bank_details.ifsc_code": "11-character bank branch IFSC code for Direct Benefit Transfer (DBT).",
    "bank_details.account_number_last4": "Last 4 digits of your bank account number (masked for safety).",
    "aadhaar_last4": "Only the last 4 digits of your Aadhaar number (never enter full 12 digits here).",
    "education_level": "Current highest or enrolled education level (e.g., undergraduate).",
    "currently_enrolled": "Whether you are actively enrolled in a recognized institution.",
    "social_category": "Self-declared social category (SC/ST/OBC/EWS/General) if applicable.",
    "bpl_card_holder": "Whether your household holds a valid Below Poverty Line (BPL) card.",
    "disability.has_disability": "Voluntarily supplied disability status (leave blank if you prefer not to disclose).",
    "disability.disability_percentage": "Certified disability percentage from medical board / UDID card.",
}


def _is_sensitive_field(field_path: str) -> bool:
    low = field_path.lower()
    return any(marker in low for marker in SENSITIVE_FIELD_MARKERS)


def _friendly_label(field_path: str) -> str:
    return field_path.replace(".", " ").replace("_", " ").title()


class SmartFormCopilot:
    """Guided application form assistant with explicit sensitive-data approval gates."""

    def __init__(self, form_validator: ApplicationFormValidator | None = None) -> None:
        self._validator = form_validator or ApplicationFormValidator()

    def build_draft_guidance(
        self,
        scheme: SchemeDefinition,
        profile: UserProfile,
        documents: list[SupportingDocument] | None = None,
        approved_fields: set[str] | None = None,
        draft_overrides: dict[str, Any] | None = None,
        reference_date: date | None = None,
    ) -> CopilotDraftResponse:
        """Analyze form fields, explain meanings, flag mismatches, and gate sensitive auto-fill."""
        approved = approved_fields or set()
        overrides = draft_overrides or {}
        uploads = documents or []

        validation = self._validator.validate(
            scheme=scheme,
            profile=profile,
            documents=uploads,
            draft_overrides=overrides,
            reference_date=reference_date,
        )
        inconsistent_set = {f.field for f in validation.consistency_findings}

        suggestions: list[CopilotFieldSuggestion] = []
        missing_fields: list[str] = []
        pending_sensitive: list[str] = []
        draft_answers: dict[str, Any] = {}

        # Extract candidate hints from uploaded documents as secondary source.
        doc_candidates: dict[str, tuple[Any, str]] = {}
        for doc in uploads:
            if doc.extraction_failed:
                continue
            for key, val in doc.extracted_fields.items():
                if not is_value_missing(val) and key not in doc_candidates:
                    doc_candidates[key] = (val, f"document:{doc.document_id}")

        for field_path in scheme.required_application_fields:
            sensitive = _is_sensitive_field(field_path)
            explanation = FIELD_EXPLANATIONS.get(
                field_path, f"Required scheme application field: {_friendly_label(field_path)}."
            )

            # Determine candidate value & source
            if field_path in overrides and not is_value_missing(overrides[field_path]):
                value, source = overrides[field_path], "user_input"
            else:
                prof_val = get_profile_field(profile, field_path, reference_date=reference_date)
                if not is_value_missing(prof_val):
                    value, source = prof_val, "user_profile"
                elif field_path in doc_candidates:
                    value, source = doc_candidates[field_path]
                else:
                    value, source = None, None

            if isinstance(value, date):
                value = value.isoformat()

            if field_path in inconsistent_set:
                suggestions.append(
                    CopilotFieldSuggestion(
                        field_name=field_path,
                        label=_friendly_label(field_path),
                        explanation=explanation,
                        sensitive=sensitive,
                        suggested_value=mask_identifier_value(field_path, str(value))
                        if sensitive and value is not None
                        else value,
                        source=source,
                        requires_user_approval=True,
                        approved_by_user=False,
                        status="inconsistent",
                    )
                )
                continue

            if value is None:
                missing_fields.append(field_path)
                suggestions.append(
                    CopilotFieldSuggestion(
                        field_name=field_path,
                        label=_friendly_label(field_path),
                        explanation=explanation,
                        sensitive=sensitive,
                        status="missing",
                    )
                )
                continue

            # Sensitive field gate: NEVER insert into draft_answers unless explicitly approved.
            if sensitive and field_path not in approved and source != "user_input":
                pending_sensitive.append(field_path)
                suggestions.append(
                    CopilotFieldSuggestion(
                        field_name=field_path,
                        label=_friendly_label(field_path),
                        explanation=explanation,
                        sensitive=True,
                        suggested_value=mask_identifier_value(field_path, str(value)),
                        source=source,
                        requires_user_approval=True,
                        approved_by_user=False,
                        status="suggested_pending_approval",
                    )
                )
            else:
                draft_answers[field_path] = value
                suggestions.append(
                    CopilotFieldSuggestion(
                        field_name=field_path,
                        label=_friendly_label(field_path),
                        explanation=explanation,
                        sensitive=sensitive,
                        suggested_value=mask_identifier_value(field_path, str(value))
                        if sensitive
                        else value,
                        source=source,
                        requires_user_approval=sensitive,
                        approved_by_user=(field_path in approved or source == "user_input"),
                        status="filled",
                    )
                )

        return CopilotDraftResponse(
            copilot_id=f"cpl-{uuid.uuid4().hex[:10]}",
            scheme_id=scheme.scheme_id,
            scheme_name=scheme.name,
            field_suggestions=suggestions,
            missing_fields=missing_fields,
            inconsistent_fields=sorted(inconsistent_set),
            pending_sensitive_approvals=pending_sensitive,
            draft_answers=draft_answers,
            auto_submitted=False,
            submission_allowed=False,
            disclaimer=COPILOT_DISCLAIMER,
        )
