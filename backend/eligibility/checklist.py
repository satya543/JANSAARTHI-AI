"""Personalized document checklist engine with downloadable export structures."""

from __future__ import annotations

import csv
import io
import uuid
from datetime import date
from typing import Any

from backend.eligibility.models import (
    ELIGIBILITY_DISCLAIMER,
    ChecklistExport,
    ChecklistItem,
    DocumentChecklistResult,
    DocumentRequirement,
    DocumentStatus,
    SchemeDefinition,
    SupportingDocument,
    UserProfile,
)
from backend.eligibility.validators import (
    get_profile_field,
    is_value_missing,
    normalize_text,
)

DEFAULT_MIN_CONFIDENCE = 0.80


def _requirement_applies(
    req: DocumentRequirement,
    profile: UserProfile,
    reference_date: date | None = None,
) -> bool:
    """Determine whether a conditional document requirement applies to this user."""
    if req.applies_if_field_equals:
        for field_path, expected in req.applies_if_field_equals.items():
            actual = get_profile_field(profile, field_path, reference_date=reference_date)
            if is_value_missing(actual):
                return False
            if isinstance(expected, list):
                if normalize_text(actual) not in {normalize_text(v) for v in expected}:
                    return False
            elif isinstance(expected, bool):
                if actual is not expected:
                    return False
            elif normalize_text(actual) != normalize_text(expected):
                return False

    if req.applies_if_field_gte:
        for field_path, threshold in req.applies_if_field_gte.items():
            actual = get_profile_field(profile, field_path, reference_date=reference_date)
            if is_value_missing(actual):
                return False
            try:
                if float(actual) < float(threshold):
                    return False
            except (TypeError, ValueError):
                return False

    return True


def _find_matching_document(
    req: DocumentRequirement,
    documents: list[SupportingDocument],
) -> SupportingDocument | None:
    """Find the best matching supporting document by normalized type or accepted alias."""
    accepted_types = {normalize_text(req.document_type)}
    accepted_types.update(normalize_text(alt) for alt in req.accepted_alternatives)

    matches = [d for d in documents if normalize_text(d.document_type) in accepted_types]
    if not matches:
        return None

    # Prefer verified, non-failed, highest-confidence, most recently issued document.
    matches.sort(
        key=lambda d: (
            not d.extraction_failed,
            d.verified_by_user,
            d.extraction_confidence,
            d.issue_date or date.min,
        ),
        reverse=True,
    )
    return matches[0]


def _evaluate_review_reasons(
    req: DocumentRequirement,
    doc: SupportingDocument,
    reference_date: date,
    min_confidence: float,
) -> tuple[DocumentStatus, list[str]]:
    reasons: list[str] = []

    if doc.expiry_date is not None and doc.expiry_date < reference_date:
        reasons.append(
            f"Document expired on {doc.expiry_date.isoformat()}; obtain a renewed copy."
        )
        return DocumentStatus.EXPIRED, reasons

    if req.max_validity_days is not None and doc.issue_date is not None:
        age_days = (reference_date - doc.issue_date).days
        if age_days > req.max_validity_days:
            reasons.append(
                f"Document was issued {age_days} days ago, exceeding the {req.max_validity_days}-day validity limit."
            )
            return DocumentStatus.EXPIRED, reasons

    if doc.extraction_failed:
        reasons.append(
            f"Automated extraction failed ({doc.failure_reason or 'unreadable file'}); user review required."
        )

    if doc.extraction_confidence < min_confidence:
        reasons.append(
            f"Extraction confidence ({doc.extraction_confidence:.2f}) is below threshold ({min_confidence:.2f}); please verify fields."
        )

    unverified_fields = [fd.field_name for fd in doc.field_details if fd.needs_manual_verification]
    if unverified_fields and not doc.verified_by_user:
        reasons.append(
            f"Extracted fields require manual verification: {', '.join(unverified_fields)}."
        )

    if reasons:
        return DocumentStatus.REQUIRES_REVIEW, reasons
    return DocumentStatus.AVAILABLE, []


def _build_export(
    scheme: SchemeDefinition,
    user_id: str,
    mandatory_items: list[ChecklistItem],
    optional_items: list[ChecklistItem],
) -> ChecklistExport:
    all_items = mandatory_items + optional_items

    # CSV export
    csv_buf = io.StringIO()
    writer = csv.writer(csv_buf)
    writer.writerow(
        [
            "document_type",
            "display_name",
            "requirement",
            "status",
            "issuing_authority",
            "action_required",
        ]
    )
    for item in all_items:
        writer.writerow(
            [
                item.document_type,
                item.display_name,
                "mandatory" if item.mandatory else "optional",
                item.status.value,
                item.issuing_authority or "",
                item.action_required or "",
            ]
        )

    # Markdown export
    lines = [
        f"# Document Checklist: {scheme.name}",
        "",
        f"Scheme ID: `{scheme.scheme_id}` | User ID: `{user_id}`",
        "",
        "## Mandatory Documents",
    ]
    for item in mandatory_items:
        marker = "x" if item.status == DocumentStatus.AVAILABLE else " "
        note = f" — {item.action_required}" if item.action_required else ""
        lines.append(f"- [{marker}] **{item.display_name}** (`{item.status.value}`){note}")

    if optional_items:
        lines.extend(["", "## Optional Documents"])
        for item in optional_items:
            marker = "x" if item.status == DocumentStatus.AVAILABLE else " "
            note = f" — {item.action_required}" if item.action_required else ""
            lines.append(f"- [{marker}] {item.display_name} (`{item.status.value}`){note}")

    lines.extend(["", f"> {ELIGIBILITY_DISCLAIMER}"])

    json_payload: dict[str, Any] = {
        "scheme_id": scheme.scheme_id,
        "scheme_name": scheme.name,
        "user_id": user_id,
        "mandatory_documents": [i.model_dump(mode="json") for i in mandatory_items],
        "optional_documents": [i.model_dump(mode="json") for i in optional_items],
        "disclaimer": ELIGIBILITY_DISCLAIMER,
    }

    return ChecklistExport(
        filename_base=f"jansaarthi-checklist-{scheme.scheme_id}",
        markdown="\n".join(lines),
        csv_content=csv_buf.getvalue(),
        json_payload=json_payload,
    )


class DocumentChecklistEngine:
    """Generate personalized, exportable document checklists for a scheme."""

    def __init__(self, min_extraction_confidence: float = DEFAULT_MIN_CONFIDENCE) -> None:
        self._min_confidence = min_extraction_confidence

    def generate(
        self,
        scheme: SchemeDefinition,
        profile: UserProfile,
        documents: list[SupportingDocument] | None = None,
        reference_date: date | None = None,
    ) -> DocumentChecklistResult:
        """Build a personalized document checklist from scheme requirements and user uploads."""
        ref_date = reference_date or date.today()
        available_uploads = documents or []

        mandatory_items: list[ChecklistItem] = []
        optional_items: list[ChecklistItem] = []
        available_items: list[ChecklistItem] = []
        missing_items: list[ChecklistItem] = []
        review_items: list[ChecklistItem] = []

        for req in scheme.required_documents:
            if not _requirement_applies(req, profile, reference_date=ref_date):
                continue

            matched = _find_matching_document(req, available_uploads)
            if matched is None:
                status = DocumentStatus.MISSING
                reasons: list[str] = []
                action = (
                    f"Obtain and upload {req.display_name}"
                    + (f" (or {', '.join(req.accepted_alternatives)})" if req.accepted_alternatives else "")
                    + "."
                )
            else:
                status, reasons = _evaluate_review_reasons(
                    req=req,
                    doc=matched,
                    reference_date=ref_date,
                    min_confidence=self._min_confidence,
                )
                if status == DocumentStatus.AVAILABLE:
                    action = None
                elif status == DocumentStatus.EXPIRED:
                    action = f"Upload a renewed/valid copy of {req.display_name}."
                else:
                    action = f"Review and confirm extracted details for {req.display_name}."

            item = ChecklistItem(
                document_type=req.document_type,
                display_name=req.display_name,
                description=req.description,
                mandatory=req.mandatory,
                status=status,
                matched_document_id=matched.document_id if matched else None,
                matched_document_type=matched.document_type if matched else None,
                accepted_alternatives=list(req.accepted_alternatives),
                issuing_authority=req.issuing_authority,
                condition_note=req.condition_note,
                review_reasons=reasons,
                action_required=action,
                evidence=list(req.evidence),
            )

            if req.mandatory:
                mandatory_items.append(item)
            else:
                optional_items.append(item)

            if status == DocumentStatus.AVAILABLE:
                available_items.append(item)
            elif status == DocumentStatus.MISSING:
                missing_items.append(item)
            else:
                # Both EXPIRED and REQUIRES_REVIEW need user attention.
                review_items.append(item)

        satisfied_mandatory = sum(
            1 for item in mandatory_items if item.status == DocumentStatus.AVAILABLE
        )
        export = _build_export(
            scheme=scheme,
            user_id=profile.user_id,
            mandatory_items=mandatory_items,
            optional_items=optional_items,
        )

        return DocumentChecklistResult(
            checklist_id=f"chk-{uuid.uuid4().hex[:12]}",
            user_id=profile.user_id,
            scheme_id=scheme.scheme_id,
            scheme_name=scheme.name,
            mandatory_documents=mandatory_items,
            optional_documents=optional_items,
            available_documents=available_items,
            missing_documents=missing_items,
            documents_requiring_review=review_items,
            total_mandatory_count=len(mandatory_items),
            satisfied_mandatory_count=satisfied_mandatory,
            export=export,
            disclaimer=ELIGIBILITY_DISCLAIMER,
        )
