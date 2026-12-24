"""Tests for personalized document checklist generation and exports."""

from __future__ import annotations

import csv
import io
from datetime import date

from backend.eligibility.checklist import DocumentChecklistEngine
from backend.eligibility.models import (
    DocumentRequirement,
    DocumentStatus,
    SchemeDefinition,
    SupportingDocument,
    UserProfile,
)


def test_checklist_matches_alternatives_and_exports(
    schemes,
    eligible_farmer_profile,
    farmer_documents,
    reference_date,
):
    result = DocumentChecklistEngine().generate(
        scheme=schemes["pm-kisan"],
        profile=eligible_farmer_profile,
        documents=farmer_documents,
        reference_date=reference_date,
    )

    assert result.total_mandatory_count == 3
    assert result.satisfied_mandatory_count == 3
    assert len(result.available_documents) == 3
    assert len(result.documents_requiring_review) == 0
    # Optional residence_proof is missing
    assert len(result.optional_documents) == 1
    assert len(result.missing_documents) == 1
    assert result.missing_documents[0].document_type == "residence_proof"

    # Verify downloadable exports
    assert result.export is not None
    assert result.export.filename_base == "jansaarthi-checklist-pm-kisan"
    assert "# Document Checklist:" in result.export.markdown
    assert "- [x] **Identity Proof" in result.export.markdown

    parsed_csv = list(csv.DictReader(io.StringIO(result.export.csv_content)))
    assert len(parsed_csv) == 4
    assert parsed_csv[0]["status"] == "available"
    assert result.export.json_payload["scheme_id"] == "pm-kisan"


def test_checklist_flags_low_confidence_expired_and_failed_docs(
    schemes,
    student_profile,
    low_confidence_income_doc,
    reference_date,
):
    expired_bonafide = SupportingDocument(
        document_id="doc-bonafide-old",
        document_type="bonafide_certificate",
        issue_date=date(2024, 1, 1),  # Exceeds 365 days max_validity_days
        verified_by_user=True,
        extraction_confidence=0.95,
    )
    failed_marksheet = SupportingDocument(
        document_id="doc-marksheet-bad",
        document_type="marksheet",
        extraction_failed=True,
        failure_reason="blurry_scan",
        extraction_confidence=0.0,
    )

    result = DocumentChecklistEngine().generate(
        scheme=schemes["nsp-post-matric-scholarship"],
        profile=student_profile,
        documents=[low_confidence_income_doc, expired_bonafide, failed_marksheet],
        reference_date=reference_date,
    )

    by_type = {item.document_type: item for item in result.mandatory_documents}
    assert by_type["income_certificate"].status == DocumentStatus.REQUIRES_REVIEW
    assert by_type["bonafide_certificate"].status == DocumentStatus.EXPIRED
    assert by_type["marksheet"].status == DocumentStatus.REQUIRES_REVIEW
    assert by_type["bank_passbook"].status == DocumentStatus.MISSING
    assert result.satisfied_mandatory_count == 0
    assert len(result.documents_requiring_review) == 3


def test_checklist_conditional_document_requirement(reference_date):
    scheme = SchemeDefinition(
        scheme_id="cond-doc-scheme",
        name="Conditional Document Scheme",
        ministry_or_department="Test",
        government_level="central",
        category="test",
        summary="Tests conditional document rules.",
        required_documents=[
            DocumentRequirement(
                document_type="disability_certificate",
                display_name="Disability Certificate",
                description="Only required if disability is disclosed.",
                mandatory=True,
                applies_if_field_equals={"disability.has_disability": True},
            ),
            DocumentRequirement(
                document_type="identity_proof",
                display_name="Identity Proof",
                description="Always required.",
                mandatory=True,
            ),
        ],
    )
    profile_without = UserProfile(user_id="u-no-pwd")
    res_without = DocumentChecklistEngine().generate(scheme, profile_without, reference_date=reference_date)
    assert [d.document_type for d in res_without.mandatory_documents] == ["identity_proof"]
