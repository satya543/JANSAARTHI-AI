"""Normalized scheme comparison engine for JANSAARTHI-AI.

Compares schemes across eligibility conditions, income limits, age restrictions,
benefits, required documents, application dates, state restrictions, and
application procedures while explicitly flagging unavailable or conflicting data.
"""

from __future__ import annotations

import json
import uuid
from datetime import date
from typing import Any

from backend.eligibility.models import (
    ELIGIBILITY_DISCLAIMER,
    ComparisonAttributeRow,
    ComparisonAttributeStatus,
    EligibilityStatus,
    SchemeComparisonResult,
    SchemeDefinition,
    SourceStatus,
    UserProfile,
)
from backend.eligibility.rule_engine import EligibilityEngine


def _normalize_for_equality(value: Any) -> str:
    return json.dumps(value, sort_keys=True, default=str)


def _format_benefits(scheme: SchemeDefinition) -> list[dict[str, Any]] | None:
    if not scheme.benefits:
        return None
    return [
        {
            "benefit_type": b.benefit_type,
            "summary": b.summary,
            "amount_inr": b.amount_inr,
            "frequency": b.frequency,
            "notes": b.notes,
        }
        for b in scheme.benefits
    ]


def _format_age_range(scheme: SchemeDefinition) -> dict[str, Any] | None:
    if scheme.min_age is None and scheme.max_age is None:
        return None
    return {
        "min_age": scheme.min_age,
        "max_age": scheme.max_age,
        "label": (
            f"{scheme.min_age if scheme.min_age is not None else 0}"
            f" to {scheme.max_age if scheme.max_age is not None else 'no upper limit'} years"
        ),
    }


def _format_income_limit(scheme: SchemeDefinition) -> dict[str, Any] | None:
    if scheme.income_limit_inr is None and not scheme.income_limit_note:
        return None
    return {
        "limit_inr": scheme.income_limit_inr,
        "note": scheme.income_limit_note,
    }


def _format_application_window(scheme: SchemeDefinition) -> dict[str, Any]:
    window = scheme.application_window
    return {
        "is_rolling": window.is_rolling,
        "open_date": window.open_date.isoformat() if window.open_date else None,
        "close_date": window.close_date.isoformat() if window.close_date else None,
        "academic_or_fiscal_year": window.academic_or_fiscal_year,
        "status_note": window.status_note,
        "source_status": window.source_status.value,
    }


def _format_states(scheme: SchemeDefinition) -> dict[str, Any]:
    states = scheme.applicable_states or ["ALL"]
    is_national = any(s.upper() == "ALL" for s in states)
    return {
        "nationwide": is_national,
        "states": ["ALL"] if is_national else sorted(states),
    }


def _format_documents(scheme: SchemeDefinition) -> list[dict[str, Any]] | None:
    if not scheme.required_documents:
        return None
    return [
        {
            "document_type": d.document_type,
            "display_name": d.display_name,
            "mandatory": d.mandatory,
            "accepted_alternatives": list(d.accepted_alternatives),
        }
        for d in scheme.required_documents
    ]


def _format_rules(scheme: SchemeDefinition) -> list[dict[str, Any]] | None:
    if not scheme.rules:
        return None
    return [
        {
            "rule_id": r.rule_id,
            "label": r.label,
            "field": r.field,
            "operator": r.operator.value,
            "expected_value": r.value,
            "severity": r.severity.value,
        }
        for r in scheme.rules
    ]


def _determine_row_status(
    schemes: list[SchemeDefinition],
    values: dict[str, Any],
    attribute_keys: tuple[str, ...],
    explicit_conflict: bool = False,
) -> tuple[ComparisonAttributeStatus, list[str]]:
    notes: list[str] = []
    has_conflict = explicit_conflict
    has_unavailable = False

    for scheme in schemes:
        for key in attribute_keys:
            if key in scheme.conflicting_fields:
                has_conflict = True
                notes.append(f"{scheme.scheme_id}: conflict in {key} - {scheme.conflicting_fields[key]}")
            if key in scheme.unavailable_fields:
                has_unavailable = True
                notes.append(f"{scheme.scheme_id}: {key} is marked unavailable.")

    if any(v is None for v in values.values()):
        has_unavailable = True
        missing_schemes = [sid for sid, v in values.items() if v is None]
        notes.append(f"Data unavailable for: {', '.join(missing_schemes)}.")

    if has_conflict:
        return ComparisonAttributeStatus.CONFLICTING, notes
    if has_unavailable:
        return ComparisonAttributeStatus.UNAVAILABLE, notes

    serialized = {_normalize_for_equality(v) for v in values.values()}
    if len(serialized) == 1:
        return ComparisonAttributeStatus.IDENTICAL, notes
    return ComparisonAttributeStatus.DIFFERS, notes


class SchemeComparisonEngine:
    """Compare two or more normalized government schemes side-by-side."""

    def __init__(self, eligibility_engine: EligibilityEngine | None = None) -> None:
        self._eligibility_engine = eligibility_engine or EligibilityEngine()

    def compare(
        self,
        schemes: list[SchemeDefinition],
        user_profile: UserProfile | None = None,
        reference_date: date | None = None,
    ) -> SchemeComparisonResult:
        """Build a normalized comparison matrix across the supplied schemes."""
        if len(schemes) < 2:
            raise ValueError("At least two schemes are required for comparison.")

        scheme_ids = [s.scheme_id for s in schemes]
        if len(set(scheme_ids)) != len(scheme_ids):
            raise ValueError("Duplicate scheme_id values cannot be compared together.")

        scheme_names = {s.scheme_id: s.name for s in schemes}
        flagged_unavailable: dict[str, list[str]] = {}
        flagged_conflicts: dict[str, dict[str, str]] = {}

        for s in schemes:
            unavail = list(s.unavailable_fields)
            if s.official_portal_url is None and "official_portal_url" not in unavail:
                unavail.append("official_portal_url")
            if s.income_limit_inr is None and not s.income_limit_note and "income_limit_inr" not in unavail:
                unavail.append("income_limit_inr")
            if unavail:
                flagged_unavailable[s.scheme_id] = sorted(set(unavail))

            conflicts = dict(s.conflicting_fields)
            if s.application_window.source_status == SourceStatus.CONFLICTING:
                conflicts.setdefault(
                    "application_window",
                    s.application_window.status_note or "Application dates have conflicting sources.",
                )
            if conflicts:
                flagged_conflicts[s.scheme_id] = conflicts

        specs: list[tuple[str, str, tuple[str, ...], Any, bool]] = [
            (
                "eligibility_conditions",
                "Eligibility Conditions",
                ("rules",),
                {s.scheme_id: _format_rules(s) for s in schemes},
                False,
            ),
            (
                "income_limits",
                "Income Limits",
                ("income_limit_inr", "income_limit_note"),
                {s.scheme_id: _format_income_limit(s) for s in schemes},
                False,
            ),
            (
                "age_restrictions",
                "Age Restrictions",
                ("min_age", "max_age"),
                {s.scheme_id: _format_age_range(s) for s in schemes},
                False,
            ),
            (
                "benefits",
                "Benefits",
                ("benefits", "benefits.exact_amount_inr"),
                {s.scheme_id: _format_benefits(s) for s in schemes},
                False,
            ),
            (
                "required_documents",
                "Required Documents",
                ("required_documents",),
                {s.scheme_id: _format_documents(s) for s in schemes},
                False,
            ),
            (
                "application_dates",
                "Application Dates",
                ("application_window", "application_window.close_date", "application_window.open_date"),
                {s.scheme_id: _format_application_window(s) for s in schemes},
                any(s.application_window.source_status == SourceStatus.CONFLICTING for s in schemes),
            ),
            (
                "state_restrictions",
                "State Restrictions",
                ("applicable_states",),
                {s.scheme_id: _format_states(s) for s in schemes},
                False,
            ),
            (
                "application_procedures",
                "Application Procedures",
                ("application_procedure",),
                {s.scheme_id: list(s.application_procedure) if s.application_procedure else None for s in schemes},
                False,
            ),
        ]

        matrix: list[ComparisonAttributeRow] = []
        for attr_key, label, conflict_keys, values, explicit_conflict in specs:
            status, notes = _determine_row_status(
                schemes=schemes,
                values=values,
                attribute_keys=conflict_keys,
                explicit_conflict=explicit_conflict,
            )
            matrix.append(
                ComparisonAttributeRow(
                    attribute=attr_key,
                    label=label,
                    status=status,
                    values_by_scheme=values,
                    notes=notes,
                )
            )

        snapshot: dict[str, EligibilityStatus] | None = None
        if user_profile is not None:
            snapshot = {
                s.scheme_id: self._eligibility_engine.assess(
                    profile=user_profile,
                    scheme=s,
                    reference_date=reference_date,
                ).status
                for s in schemes
            }

        return SchemeComparisonResult(
            comparison_id=f"cmp-{uuid.uuid4().hex[:12]}",
            scheme_ids=scheme_ids,
            scheme_names=scheme_names,
            matrix=matrix,
            flagged_unavailable=flagged_unavailable,
            flagged_conflicts=flagged_conflicts,
            user_eligibility_snapshot=snapshot,
            disclaimer=ELIGIBILITY_DISCLAIMER,
        )
