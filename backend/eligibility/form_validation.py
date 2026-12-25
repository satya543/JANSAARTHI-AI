"""Application form validation, cross-document consistency checks, and draft builder.

Safety guarantee:
- Never automatically submits any government application.
- Draft payloads explicitly carry `auto_submitted=False` and `submission_allowed=False`.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from backend.eligibility.checklist import DocumentChecklistEngine
from backend.eligibility.models import (
    AUTO_SUBMISSION_DISCLAIMER,
    ConsistencyFinding,
    DraftApplicationPayload,
    FormValidationResult,
    SchemeDefinition,
    SupportingDocument,
    UserProfile,
    ValidationIssue,
    ValidationSeverity,
)
from backend.eligibility.readiness import ApplicationReadinessEngine
from backend.eligibility.validators import (
    compute_age,
    get_profile_field,
    is_value_missing,
    normalize_person_name,
    normalize_state,
    validate_format,
    validate_user_profile,
)


def _parse_iso_date(value: Any) -> date | None:
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value.strip())
        except ValueError:
            return None
    return None


def _check_cross_document_consistency(
    profile: UserProfile,
    documents: list[SupportingDocument],
    reference_date: date,
) -> list[ConsistencyFinding]:
    """Compare profile values against extracted fields across supporting documents."""
    findings: list[ConsistencyFinding] = []

    # 1. Name consistency
    name_sources: dict[str, str] = {}
    if profile.full_name:
        name_sources["user_profile"] = profile.full_name
    for doc in documents:
        if doc.extraction_failed:
            findings.append(
                ConsistencyFinding(
                    finding_id=f"cns-{uuid.uuid4().hex[:8]}",
                    field="document_extraction",
                    documents_involved=[doc.document_id],
                    values_found={doc.document_id: doc.failure_reason or "extraction_failed"},
                    severity=ValidationSeverity.ERROR,
                    message=f"Extraction failed for document '{doc.document_type}' ({doc.document_id}).",
                    recommended_action="Re-upload a clearer scan or manually enter and verify document values.",
                )
            )
            continue

        if doc.expiry_date is not None and doc.expiry_date < reference_date:
            findings.append(
                ConsistencyFinding(
                    finding_id=f"cns-{uuid.uuid4().hex[:8]}",
                    field="expiry_date",
                    documents_involved=[doc.document_id],
                    values_found={doc.document_id: doc.expiry_date.isoformat()},
                    severity=ValidationSeverity.ERROR,
                    message=f"Document '{doc.document_type}' expired on {doc.expiry_date.isoformat()}.",
                    recommended_action="Upload a valid, unexpired document before submitting to the official portal.",
                )
            )

        extracted_name = doc.extracted_fields.get("full_name") or doc.extracted_fields.get("name")
        if extracted_name:
            name_sources[doc.document_id] = str(extracted_name)

    normalized_names = {k: normalize_person_name(v) for k, v in name_sources.items() if normalize_person_name(v)}
    if len(set(normalized_names.values())) > 1:
        findings.append(
            ConsistencyFinding(
                finding_id=f"cns-{uuid.uuid4().hex[:8]}",
                field="full_name",
                documents_involved=list(normalized_names.keys()),
                values_found={k: name_sources[k] for k in normalized_names},
                severity=ValidationSeverity.ERROR,
                message="Applicant name does not match consistently across profile and supporting documents.",
                recommended_action="Verify spelling differences (initials, middle name, or OCR errors) before applying.",
            )
        )

    # 2. Date of birth consistency
    dob_sources: dict[str, str] = {}
    if profile.date_of_birth is not None:
        dob_sources["user_profile"] = profile.date_of_birth.isoformat()
    for doc in documents:
        if doc.extraction_failed:
            continue
        raw_dob = doc.extracted_fields.get("date_of_birth") or doc.extracted_fields.get("dob")
        parsed = _parse_iso_date(raw_dob)
        if raw_dob is not None and parsed is None:
            findings.append(
                ConsistencyFinding(
                    finding_id=f"cns-{uuid.uuid4().hex[:8]}",
                    field="date_of_birth",
                    documents_involved=[doc.document_id],
                    values_found={doc.document_id: str(raw_dob)},
                    severity=ValidationSeverity.WARNING,
                    message=f"Invalid date of birth format extracted from '{doc.document_type}'.",
                    recommended_action="Confirm date of birth in ISO YYYY-MM-DD format.",
                )
            )
        elif parsed is not None:
            dob_sources[doc.document_id] = parsed.isoformat()

    if len(set(dob_sources.values())) > 1:
        findings.append(
            ConsistencyFinding(
                finding_id=f"cns-{uuid.uuid4().hex[:8]}",
                field="date_of_birth",
                documents_involved=list(dob_sources.keys()),
                values_found=dob_sources,
                severity=ValidationSeverity.ERROR,
                message="Date of birth differs across profile and supporting documents.",
                recommended_action="Reconcile DOB across identity proof and profile before proceeding.",
            )
        )

    # Also cross-check extracted DOB against explicit profile.age
    if profile.age is not None and profile.date_of_birth is None:
        for doc_id, iso_dob in dob_sources.items():
            parsed = _parse_iso_date(iso_dob)
            if parsed is not None:
                implied_age = compute_age(parsed, reference_date=reference_date)
                if implied_age != profile.age:
                    findings.append(
                        ConsistencyFinding(
                            finding_id=f"cns-{uuid.uuid4().hex[:8]}",
                            field="age",
                            documents_involved=["user_profile", doc_id],
                            values_found={"user_profile": profile.age, doc_id: implied_age},
                            severity=ValidationSeverity.ERROR,
                            message=(
                                f"Profile age ({profile.age}) differs from age implied by document "
                                f"{doc_id} ({implied_age})."
                            ),
                            recommended_action="Update profile age or verify extracted DOB.",
                        )
                    )

    # 3. State consistency
    state_sources: dict[str, str] = {}
    if profile.state:
        norm = normalize_state(profile.state)
        if norm:
            state_sources["user_profile"] = norm
    for doc in documents:
        if doc.extraction_failed:
            continue
        raw_state = doc.extracted_fields.get("state")
        if raw_state:
            norm = normalize_state(str(raw_state))
            if norm:
                state_sources[doc.document_id] = norm

    if len(set(state_sources.values())) > 1:
        findings.append(
            ConsistencyFinding(
                finding_id=f"cns-{uuid.uuid4().hex[:8]}",
                field="state",
                documents_involved=list(state_sources.keys()),
                values_found=state_sources,
                severity=ValidationSeverity.WARNING,
                message="State of residence differs across profile and supporting documents.",
                recommended_action="Confirm current residential state and provide updated residence proof if relocated.",
            )
        )

    # 4. Annual family income consistency (1% tolerance for rounding)
    income_sources: dict[str, float] = {}
    if profile.annual_family_income_inr is not None:
        income_sources["user_profile"] = float(profile.annual_family_income_inr)
    for doc in documents:
        if doc.extraction_failed:
            continue
        raw_income = doc.extracted_fields.get("annual_family_income_inr")
        if raw_income is None:
            raw_income = doc.extracted_fields.get("annual_income")
        if raw_income is not None:
            try:
                parsed_income = float(raw_income)
                if parsed_income < 0:
                    raise ValueError("negative income")
                income_sources[doc.document_id] = parsed_income
            except (TypeError, ValueError):
                findings.append(
                    ConsistencyFinding(
                        finding_id=f"cns-{uuid.uuid4().hex[:8]}",
                        field="annual_family_income_inr",
                        documents_involved=[doc.document_id],
                        values_found={doc.document_id: str(raw_income)},
                        severity=ValidationSeverity.ERROR,
                        message=f"Invalid income value extracted from '{doc.document_type}'.",
                        recommended_action="Verify and re-enter the exact annual family income from the certificate.",
                    )
                )

    if len(income_sources) > 1:
        vals = list(income_sources.values())
        max_val = max(vals)
        min_val = min(vals)
        tolerance = max(1.0, max_val * 0.01)
        if (max_val - min_val) > tolerance:
            findings.append(
                ConsistencyFinding(
                    finding_id=f"cns-{uuid.uuid4().hex[:8]}",
                    field="annual_family_income_inr",
                    documents_involved=list(income_sources.keys()),
                    values_found=income_sources,
                    severity=ValidationSeverity.ERROR,
                    message="Annual family income differs between profile and income certificate.",
                    recommended_action="Update profile income to match the latest valid income certificate.",
                )
            )

    return findings


class ApplicationFormValidator:
    """Validate draft application fields, formats, and cross-document consistency."""

    def __init__(
        self,
        checklist_engine: DocumentChecklistEngine | None = None,
        readiness_engine: ApplicationReadinessEngine | None = None,
    ) -> None:
        self._checklist_engine = checklist_engine or DocumentChecklistEngine()
        self._readiness_engine = readiness_engine or ApplicationReadinessEngine(
            checklist_engine=self._checklist_engine
        )

    def validate(
        self,
        scheme: SchemeDefinition,
        profile: UserProfile,
        documents: list[SupportingDocument] | None = None,
        draft_overrides: dict[str, Any] | None = None,
        reference_date: date | None = None,
    ) -> FormValidationResult:
        """Validate a draft application for a scheme without ever auto-submitting."""
        ref_date = reference_date or date.today()
        uploads = documents or []
        overrides = draft_overrides or {}

        issues: list[ValidationIssue] = validate_user_profile(profile, reference_date=ref_date)

        # Evaluate required fields using profile + optional draft overrides.
        application_fields: dict[str, Any] = {}
        missing_required: list[str] = []

        for field_path in scheme.required_application_fields:
            if field_path in overrides:
                value = overrides[field_path]
                source = "draft_override"
            else:
                value = get_profile_field(profile, field_path, reference_date=ref_date)
                source = "profile"

            application_fields[field_path] = (
                value.isoformat() if isinstance(value, date) else value
            )

            if is_value_missing(value):
                missing_required.append(field_path)
                issues.append(
                    ValidationIssue(
                        field=field_path,
                        code="missing_required_field",
                        message=f"Required application field '{field_path}' is missing.",
                        severity=ValidationSeverity.ERROR,
                        source=source,
                    )
                )
            elif source == "draft_override":
                fmt_issue = validate_format(field_path, value)
                if fmt_issue is not None:
                    fmt_issue.source = "draft_override"
                    issues.append(fmt_issue)

        # Validate any additional override fields not in required_application_fields
        for field_path, value in overrides.items():
            if field_path not in application_fields:
                application_fields[field_path] = (
                    value.isoformat() if isinstance(value, date) else value
                )
                fmt_issue = validate_format(field_path, value)
                if fmt_issue is not None:
                    fmt_issue.source = "draft_override"
                    issues.append(fmt_issue)

        consistency_findings = _check_cross_document_consistency(
            profile=profile,
            documents=uploads,
            reference_date=ref_date,
        )

        checklist = self._checklist_engine.generate(
            scheme=scheme,
            profile=profile,
            documents=uploads,
            reference_date=ref_date,
        )
        readiness = self._readiness_engine.calculate(
            scheme=scheme,
            profile=profile,
            documents=uploads,
            checklist=checklist,
            consistency_findings=consistency_findings,
            field_issues=issues,
            reference_date=ref_date,
        )

        has_field_errors = any(i.severity == ValidationSeverity.ERROR for i in issues)
        has_consistency_errors = any(
            f.severity == ValidationSeverity.ERROR for f in consistency_findings
        )
        is_valid = (not missing_required) and (not has_field_errors) and (not has_consistency_errors)

        draft = DraftApplicationPayload(
            draft_id=f"drf-{uuid.uuid4().hex[:12]}",
            user_id=profile.user_id,
            scheme_id=scheme.scheme_id,
            scheme_name=scheme.name,
            application_fields=application_fields,
            attached_document_ids=[d.document_id for d in uploads if not d.extraction_failed],
            is_ready_for_user_review=is_valid and readiness.preparation_percentage == 100.0,
            auto_submitted=False,
            submission_allowed=False,
            official_portal_url=scheme.official_portal_url,
            notice=AUTO_SUBMISSION_DISCLAIMER,
        )

        return FormValidationResult(
            validation_id=f"val-{uuid.uuid4().hex[:12]}",
            user_id=profile.user_id,
            scheme_id=scheme.scheme_id,
            scheme_name=scheme.name,
            is_valid=is_valid,
            missing_required_fields=missing_required,
            field_issues=issues,
            consistency_findings=consistency_findings,
            readiness_report=readiness,
            draft_application=draft,
            auto_submitted=False,
            disclaimer=AUTO_SUBMISSION_DISCLAIMER,
        )
