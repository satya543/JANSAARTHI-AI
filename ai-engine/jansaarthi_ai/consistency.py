"""Document Consistency Assistant (Phase 9).

Preliminary cross-document consistency checking across:
- Name mismatches
- DOB inconsistencies
- Address differences
- Expired dates
- Missing fields
- Unreadable scans / failed extraction
- Conflicting information

Strict safeguards:
- NOT official identity authentication or fraud detection.
- PII minimized: masks identifier values and never logs raw identity documents.
"""

from __future__ import annotations

import uuid
from datetime import date

from backend.eligibility.form_validation import _check_cross_document_consistency
from backend.eligibility.models import SupportingDocument, UserProfile
from backend.eligibility.validators import normalize_text
from jansaarthi_ai.schemas import (
    CONSISTENCY_DISCLAIMER,
    ConsistencyCheckIssue,
    DocumentConsistencyReport,
)
from jansaarthi_ai.security import mask_identifier_value

_ISSUE_TYPE_MAP = {
    "full_name": "name_mismatch",
    "date_of_birth": "dob_inconsistency",
    "age": "dob_inconsistency",
    "expiry_date": "expired_date",
    "document_extraction": "unreadable_scan",
}


class DocumentConsistencyAssistant:
    """Extend Laptop 4 cross-document consistency checks with address, scan quality & PII masking."""

    def analyze(
        self,
        profile: UserProfile,
        documents: list[SupportingDocument],
        expected_fields: list[str] | None = None,
        reference_date: date | None = None,
    ) -> DocumentConsistencyReport:
        ref = reference_date or date.today()
        issues: list[ConsistencyCheckIssue] = []

        # 1. Reuse existing Laptop 4 deterministic cross-document checks
        core_findings = _check_cross_document_consistency(
            profile=profile, documents=documents, reference_date=ref
        )
        for cf in core_findings:
            issue_type = _ISSUE_TYPE_MAP.get(cf.field, "conflicting_information")
            masked_vals = {
                doc_id: mask_identifier_value(cf.field, str(val))
                for doc_id, val in cf.values_found.items()
            }
            issues.append(
                ConsistencyCheckIssue(
                    field=cf.field,
                    issue_type=issue_type,  # type: ignore[arg-type]
                    severity=cf.severity.value,  # type: ignore[arg-type]
                    documents_involved=list(cf.documents_involved),
                    masked_values=masked_vals,
                    message=cf.message,
                    recommended_action=cf.recommended_action,
                )
            )

        # 2. Address / PIN code consistency check
        pin_sources: dict[str, str] = {}
        addr_sources: dict[str, str] = {}
        if profile.address and profile.address.pin_code:
            pin_sources["user_profile"] = profile.address.pin_code.strip()
        if profile.address and profile.address.district:
            addr_sources["user_profile"] = normalize_text(profile.address.district)

        for doc in documents:
            if doc.extraction_failed:
                continue
            pin = doc.extracted_fields.get("pin_code")
            if pin:
                pin_sources[doc.document_id] = str(pin).strip()
            dist = doc.extracted_fields.get("district")
            if dist:
                addr_sources[doc.document_id] = normalize_text(str(dist))

        if len(set(pin_sources.values())) > 1:
            issues.append(
                ConsistencyCheckIssue(
                    field="address.pin_code",
                    issue_type="address_difference",
                    severity="warning",
                    documents_involved=list(pin_sources.keys()),
                    masked_values={k: mask_identifier_value("pin_code", v) for k, v in pin_sources.items()},
                    message="PIN code differs across profile and supporting documents.",
                    recommended_action="Confirm current residential address and attach updated address proof if relocated.",
                )
            )
        elif len(set(addr_sources.values())) > 1:
            issues.append(
                ConsistencyCheckIssue(
                    field="address.district",
                    issue_type="address_difference",
                    severity="warning",
                    documents_involved=list(addr_sources.keys()),
                    masked_values=addr_sources,
                    message="District differs across profile and supporting documents.",
                    recommended_action="Review district spelling or confirm updated residential address.",
                )
            )

        # 3. Missing expected extracted fields check
        if expected_fields:
            available_keys: set[str] = set()
            for doc in documents:
                if not doc.extraction_failed:
                    available_keys.update(k for k, v in doc.extracted_fields.items() if v not in (None, ""))
            for req_field in expected_fields:
                if req_field not in available_keys:
                    issues.append(
                        ConsistencyCheckIssue(
                            field=req_field,
                            issue_type="missing_field",
                            severity="info",
                            documents_involved=[],
                            masked_values={},
                            message=f"Expected field '{req_field}' was not found in any readable uploaded document.",
                            recommended_action=f"Upload a document containing '{req_field}' or enter it manually for review.",
                        )
                    )

        # 4. Low confidence / likely unreadable scan check
        for doc in documents:
            if not doc.extraction_failed and doc.extraction_confidence < 0.65:
                issues.append(
                    ConsistencyCheckIssue(
                        field="scan_quality",
                        issue_type="unreadable_scan",
                        severity="warning",
                        documents_involved=[doc.document_id],
                        masked_values={doc.document_id: f"confidence={doc.extraction_confidence:.2f}"},
                        message=(
                            f"Document '{doc.document_type}' has low extraction confidence "
                            f"({doc.extraction_confidence:.2f}); scan may be blurry or partially unreadable."
                        ),
                        recommended_action="Upload a sharper scan or manually verify every extracted field.",
                    )
                )

        has_blocking = any(i.severity in {"error", "warning"} for i in issues)
        return DocumentConsistencyReport(
            report_id=f"dcr-{uuid.uuid4().hex[:10]}",
            user_id=profile.user_id,
            issues=issues,
            is_consistent=not has_blocking,
            is_identity_authentication=False,
            is_fraud_detection=False,
            pii_minimized=True,
            disclaimer=CONSISTENCY_DISCLAIMER,
        )
