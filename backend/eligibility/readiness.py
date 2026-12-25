"""Application preparation readiness engine.

Calculates a transparent preparation percentage representing completeness of
required information, documents, format validity, and cross-document consistency.
This MUST NEVER be represented as a probability of government approval.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Literal

from backend.eligibility.checklist import DocumentChecklistEngine
from backend.eligibility.models import (
    READINESS_DISCLAIMER,
    ApplicationReadinessResult,
    ConsistencyFinding,
    DocumentChecklistResult,
    DocumentStatus,
    ReadinessComponentScore,
    SchemeDefinition,
    SupportingDocument,
    UserProfile,
    ValidationIssue,
    ValidationSeverity,
)
from backend.eligibility.validators import (
    get_profile_field,
    is_value_missing,
    validate_user_profile,
)

WEIGHT_DOCUMENTS = 40.0
WEIGHT_FIELDS = 35.0
WEIGHT_CONSISTENCY = 15.0
WEIGHT_FORMATS = 10.0


def _readiness_band(
    percentage: float,
) -> Literal["not_started", "early", "in_progress", "nearly_ready", "ready_for_user_review"]:
    if percentage <= 0:
        return "not_started"
    if percentage < 40:
        return "early"
    if percentage < 75:
        return "in_progress"
    if percentage < 100:
        return "nearly_ready"
    return "ready_for_user_review"


class ApplicationReadinessEngine:
    """Evaluate preparation progress for a scheme application draft."""

    def __init__(self, checklist_engine: DocumentChecklistEngine | None = None) -> None:
        self._checklist_engine = checklist_engine or DocumentChecklistEngine()

    def calculate(
        self,
        scheme: SchemeDefinition,
        profile: UserProfile,
        documents: list[SupportingDocument] | None = None,
        checklist: DocumentChecklistResult | None = None,
        consistency_findings: list[ConsistencyFinding] | None = None,
        field_issues: list[ValidationIssue] | None = None,
        reference_date: date | None = None,
    ) -> ApplicationReadinessResult:
        """Compute application preparation percentage with full calculation breakdown."""
        ref_date = reference_date or date.today()
        active_checklist = checklist or self._checklist_engine.generate(
            scheme=scheme,
            profile=profile,
            documents=documents,
            reference_date=ref_date,
        )
        active_issues = (
            field_issues
            if field_issues is not None
            else validate_user_profile(profile, reference_date=ref_date)
        )
        active_consistency = consistency_findings or []

        # 1. Mandatory documents (40%)
        total_docs = active_checklist.total_mandatory_count
        if total_docs > 0:
            doc_ratio = active_checklist.satisfied_mandatory_count / total_docs
            completed_docs = active_checklist.satisfied_mandatory_count
        else:
            doc_ratio = 1.0
            completed_docs = 0
        doc_points = round(doc_ratio * WEIGHT_DOCUMENTS, 2)

        missing_mandatory_docs = [
            item.display_name
            for item in active_checklist.mandatory_documents
            if item.status != DocumentStatus.AVAILABLE
        ]

        # 2. Mandatory application fields (35%)
        required_fields = list(scheme.required_application_fields)
        missing_fields = [
            field_path
            for field_path in required_fields
            if is_value_missing(get_profile_field(profile, field_path, reference_date=ref_date))
        ]
        total_fields = len(required_fields)
        completed_fields = total_fields - len(missing_fields)
        field_ratio = (completed_fields / total_fields) if total_fields > 0 else 1.0
        field_points = round(field_ratio * WEIGHT_FIELDS, 2)

        # 3. Cross-document consistency (15%)
        error_consistency = [
            f for f in active_consistency if f.severity == ValidationSeverity.ERROR
        ]
        warning_consistency = [
            f for f in active_consistency if f.severity == ValidationSeverity.WARNING
        ]
        penalty_consistency = min(1.0, len(error_consistency) * 0.5 + len(warning_consistency) * 0.25)
        # If no documents are available at all and mandatory docs are required, consistency cannot be complete.
        if total_docs > 0 and len(active_checklist.available_documents) == 0:
            consistency_ratio = 0.0
            consistency_explanation = (
                "No verified supporting documents are available yet to complete cross-document consistency checks."
            )
        else:
            consistency_ratio = round(1.0 - penalty_consistency, 4)
            consistency_explanation = (
                "No cross-document inconsistencies detected."
                if not (error_consistency or warning_consistency)
                else f"Detected {len(error_consistency)} error(s) and {len(warning_consistency)} warning(s) across documents."
            )
        consistency_points = round(consistency_ratio * WEIGHT_CONSISTENCY, 2)

        # 4. Field format validity (10%)
        format_errors = [i for i in active_issues if i.severity == ValidationSeverity.ERROR]
        if format_errors:
            format_ratio = round(max(0.0, 1.0 - (len(format_errors) * 0.25)), 4)
            format_explanation = f"{len(format_errors)} format/profile validation error(s) need correction."
        elif total_fields > 0 and completed_fields == 0:
            format_ratio = 0.0
            format_explanation = "No required fields entered yet to validate format compliance."
        else:
            format_ratio = 1.0
            format_explanation = "All provided profile and application fields match expected formats."
        format_points = round(format_ratio * WEIGHT_FORMATS, 2)

        total_percentage = round(
            min(100.0, max(0.0, doc_points + field_points + consistency_points + format_points)),
            2,
        )

        breakdown = [
            ReadinessComponentScore(
                component="mandatory_documents",
                label="Mandatory Documents Collected & Verified",
                weight_percent=WEIGHT_DOCUMENTS,
                completion_ratio=round(doc_ratio, 4),
                weighted_points=doc_points,
                completed_items=completed_docs,
                total_items=total_docs,
                explanation=(
                    f"{completed_docs} of {total_docs} mandatory document(s) are available and verified."
                    if total_docs > 0
                    else "Scheme defines no mandatory documents."
                ),
            ),
            ReadinessComponentScore(
                component="mandatory_fields",
                label="Mandatory Application Information",
                weight_percent=WEIGHT_FIELDS,
                completion_ratio=round(field_ratio, 4),
                weighted_points=field_points,
                completed_items=completed_fields,
                total_items=total_fields,
                explanation=(
                    f"{completed_fields} of {total_fields} required application field(s) are completed."
                    if total_fields > 0
                    else "Scheme defines no mandatory application fields."
                ),
            ),
            ReadinessComponentScore(
                component="document_consistency",
                label="Cross-Document Information Consistency",
                weight_percent=WEIGHT_CONSISTENCY,
                completion_ratio=consistency_ratio,
                weighted_points=consistency_points,
                completed_items=0 if (error_consistency or warning_consistency or (total_docs > 0 and len(active_checklist.available_documents) == 0)) else 1,
                total_items=1,
                explanation=consistency_explanation,
            ),
            ReadinessComponentScore(
                component="format_validity",
                label="Profile & Format Validation",
                weight_percent=WEIGHT_FORMATS,
                completion_ratio=format_ratio,
                weighted_points=format_points,
                completed_items=0 if format_errors or (total_fields > 0 and completed_fields == 0) else 1,
                total_items=1,
                explanation=format_explanation,
            ),
        ]

        remaining_steps: list[str] = []
        for field_path in missing_fields:
            remaining_steps.append(f"Fill in required field: {field_path}.")
        for issue in format_errors:
            remaining_steps.append(f"Fix validation error on {issue.field}: {issue.message}")
        for item in active_checklist.mandatory_documents:
            if item.status == DocumentStatus.MISSING:
                remaining_steps.append(f"Upload mandatory document: {item.display_name}.")
            elif item.status in {DocumentStatus.REQUIRES_REVIEW, DocumentStatus.EXPIRED}:
                remaining_steps.append(
                    f"Resolve document issue for {item.display_name}: {item.action_required or 'Review required.'}"
                )
        for finding in active_consistency:
            if finding.severity in {ValidationSeverity.ERROR, ValidationSeverity.WARNING}:
                remaining_steps.append(
                    f"Resolve consistency mismatch for {finding.field}: {finding.recommended_action}"
                )

        calculation_explanation = (
            f"Preparation score {total_percentage:.2f}% = "
            f"Documents ({doc_points:.2f}/{WEIGHT_DOCUMENTS:.0f}) + "
            f"Fields ({field_points:.2f}/{WEIGHT_FIELDS:.0f}) + "
            f"Consistency ({consistency_points:.2f}/{WEIGHT_CONSISTENCY:.0f}) + "
            f"Format validity ({format_points:.2f}/{WEIGHT_FORMATS:.0f}). "
            "This score reflects preparation completeness only, NOT approval probability."
        )

        return ApplicationReadinessResult(
            readiness_id=f"rdy-{uuid.uuid4().hex[:12]}",
            user_id=profile.user_id,
            scheme_id=scheme.scheme_id,
            scheme_name=scheme.name,
            preparation_percentage=total_percentage,
            readiness_band=_readiness_band(total_percentage),
            is_approval_probability=False,
            calculation_explanation=calculation_explanation,
            component_breakdown=breakdown,
            missing_fields=missing_fields,
            missing_mandatory_documents=missing_mandatory_docs,
            consistency_issue_count=len(error_consistency) + len(warning_consistency),
            remaining_steps=remaining_steps,
            disclaimer=READINESS_DISCLAIMER,
        )
