"""Tests for eligibility simulator, form copilot, consistency assistant, readiness, and comparison."""

from __future__ import annotations

from datetime import date

from backend.eligibility.models import EligibilityStatus, SupportingDocument
from tests.ai.conftest import FIXED_REF_DATE


def test_eligibility_simulator_andhra_pradesh_undergrad_example(
    ai_service,
    ap_student_profile,
    student_supporting_docs,
):
    sim = ai_service.simulate_eligibility(
        profile=ap_student_profile,
        scheme_id="nsp-post-matric-scholarship",
        documents=student_supporting_docs,
        reference_date=FIXED_REF_DATE,
    )
    # Age 19, ₹1,50,000 <= ₹2,50,000, undergraduate, Andhra Pradesh -> deterministic conditions satisfied;
    # NSP metadata flags conflicting close_date -> REQUIRES_REVIEW
    assert sim.decided_by == "deterministic_rule_engine"
    assert sim.llm_decided_eligibility is False
    assert sim.assessment.status == EligibilityStatus.REQUIRES_REVIEW
    satisfied_ids = {c.rule_id for c in sim.assessment.satisfied_conditions}
    assert {"nsp-age", "nsp-income", "nsp-education", "nsp-enrolled", "nsp-category"}.issubset(
        satisfied_ids
    )
    assert sim.readiness is not None
    assert sim.readiness.is_approval_probability is False
    assert "does NOT" in sim.disclaimer or "NEVER decide" in sim.disclaimer


def test_form_copilot_gates_sensitive_fields_and_never_autosubmits(
    ai_service,
    ap_student_profile,
    student_supporting_docs,
):
    draft_unapproved = ai_service.copilot_form_draft(
        scheme_id="nsp-post-matric-scholarship",
        profile=ap_student_profile,
        documents=student_supporting_docs,
        approved_fields=set(),
        reference_date=FIXED_REF_DATE,
    )
    assert draft_unapproved.auto_submitted is False
    assert draft_unapproved.submission_allowed is False
    assert "annual_family_income_inr" in draft_unapproved.pending_sensitive_approvals
    assert "annual_family_income_inr" not in draft_unapproved.draft_answers
    assert "full_name" in draft_unapproved.draft_answers

    # Once user explicitly approves sensitive field, it is included in draft_answers
    draft_approved = ai_service.copilot_form_draft(
        scheme_id="nsp-post-matric-scholarship",
        profile=ap_student_profile,
        documents=student_supporting_docs,
        approved_fields={"annual_family_income_inr"},
        reference_date=FIXED_REF_DATE,
    )
    assert draft_approved.draft_answers["annual_family_income_inr"] == 150000


def test_document_consistency_assistant_flags_address_expiry_and_scan_quality(
    ai_service,
    ap_student_profile,
):
    bad_docs = [
        SupportingDocument(
            document_id="doc-addr-diff",
            document_type="residence_proof",
            extraction_confidence=0.50,  # Low scan quality
            extracted_fields={
                "full_name": "Wrong Name",
                "pin_code": "500001",  # Differs from 530002
            },
        ),
        SupportingDocument(
            document_id="doc-exp",
            document_type="income_certificate",
            expiry_date=date(2025, 1, 1),
            extracted_fields={"annual_family_income_inr": 150000},
        ),
    ]
    report = ai_service.check_document_consistency(
        profile=ap_student_profile,
        documents=bad_docs,
        expected_fields=["bonafide_certificate_no"],
        reference_date=FIXED_REF_DATE,
    )
    assert report.is_consistent is False
    assert report.is_identity_authentication is False
    assert report.is_fraud_detection is False
    assert report.pii_minimized is True
    issue_types = {i.issue_type for i in report.issues}
    assert {"name_mismatch", "address_difference", "expired_date", "unreadable_scan", "missing_field"}.issubset(
        issue_types
    )


def test_scheme_comparison_intelligence_reuses_catalog_without_fabricating(
    ai_service,
    ap_student_profile,
):
    cmp_res = ai_service.compare_schemes(
        scheme_ids=["pm-kisan", "nsp-post-matric-scholarship"],
        user_profile=ap_student_profile,
        reference_date=FIXED_REF_DATE,
    )
    assert "nsp-post-matric-scholarship" in cmp_res.flagged_conflicts
    assert "benefits.exact_amount_inr" in cmp_res.flagged_unavailable["nsp-post-matric-scholarship"]
