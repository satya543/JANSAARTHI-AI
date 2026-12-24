"""Tests for application form validation, invalid documents, and draft safeguards."""

from __future__ import annotations

from datetime import date

from backend.eligibility.form_validation import ApplicationFormValidator
from backend.eligibility.models import (
    BankDetails,
    SupportingDocument,
    UserProfile,
)


def test_valid_application_generates_non_autosubmitted_draft(
    schemes,
    eligible_farmer_profile,
    farmer_documents,
    reference_date,
):
    result = ApplicationFormValidator().validate(
        scheme=schemes["pm-kisan"],
        profile=eligible_farmer_profile,
        documents=farmer_documents,
        reference_date=reference_date,
    )

    assert result.is_valid is True
    assert result.auto_submitted is False
    assert result.missing_required_fields == []
    assert result.consistency_findings == []
    assert result.draft_application is not None
    assert result.draft_application.auto_submitted is False
    assert result.draft_application.submission_allowed is False
    assert result.draft_application.is_ready_for_user_review is True
    assert result.readiness_report is not None
    assert result.readiness_report.preparation_percentage == 100.0


def test_detects_invalid_formats_and_raw_aadhaar(schemes, reference_date):
    bad_profile = UserProfile(
        user_id="user-bad-fmt",
        full_name="Test Citizen",
        date_of_birth=date(2030, 1, 1),  # Future DOB
        pan_number="INVALIDPAN",
        aadhaar_last4="1234 5678 9012",  # Raw 12-digit identifier forbidden
        mobile_number="12345",
        email="not-an-email",
        state="Andhra Pradesh",
        bank_details=BankDetails(
            account_number_last4="99",
            ifsc_code="BADIFSC",
        ),
    )
    result = ApplicationFormValidator().validate(
        scheme=schemes["pm-kisan"],
        profile=bad_profile,
        reference_date=reference_date,
    )

    assert result.is_valid is False
    codes = {i.code for i in result.field_issues}
    assert {
        "future_date_of_birth",
        "invalid_pan_format",
        "raw_identifier_not_allowed",
        "invalid_mobile_format",
        "invalid_email_format",
        "invalid_last4_format",
        "invalid_ifsc_format",
    }.issubset(codes)


def test_cross_document_consistency_detects_mismatches_and_expiry(
    schemes,
    eligible_farmer_profile,
    reference_date,
):
    mismatched_docs = [
        SupportingDocument(
            document_id="doc-bad-id",
            document_type="aadhaar_card",
            issue_date=date(2020, 1, 1),
            extracted_fields={
                "full_name": "Different Person",
                "date_of_birth": "1990-01-01",
                "state": "Kerala",
            },
        ),
        SupportingDocument(
            document_id="doc-bad-income",
            document_type="income_certificate",
            expiry_date=date(2025, 1, 1),  # Expired relative to FIXED_REF_DATE
            extracted_fields={
                "annual_family_income_inr": 350000,
            },
        ),
        SupportingDocument(
            document_id="doc-failed",
            document_type="bank_passbook",
            extraction_failed=True,
            failure_reason="corrupt_pdf",
        ),
    ]

    result = ApplicationFormValidator().validate(
        scheme=schemes["pm-kisan"],
        profile=eligible_farmer_profile,
        documents=mismatched_docs,
        reference_date=reference_date,
    )

    assert result.is_valid is False
    assert result.auto_submitted is False
    finding_fields = {f.field for f in result.consistency_findings}
    assert {"full_name", "date_of_birth", "state", "annual_family_income_inr", "expiry_date", "document_extraction"}.issubset(
        finding_fields
    )
    assert result.draft_application is not None
    # Failed extraction doc should not be attached to ready draft
    assert "doc-failed" not in result.draft_application.attached_document_ids
    assert result.draft_application.is_ready_for_user_review is False
