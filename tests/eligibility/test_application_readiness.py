"""Tests for application preparation readiness scoring and transparency."""

from __future__ import annotations

from backend.eligibility.models import (
    READINESS_DISCLAIMER,
    ConsistencyFinding,
    UserProfile,
    ValidationSeverity,
)
from backend.eligibility.readiness import ApplicationReadinessEngine


def test_readiness_100_percent_when_complete_and_consistent(
    schemes,
    eligible_farmer_profile,
    farmer_documents,
    reference_date,
):
    result = ApplicationReadinessEngine().calculate(
        scheme=schemes["pm-kisan"],
        profile=eligible_farmer_profile,
        documents=farmer_documents,
        reference_date=reference_date,
    )

    assert result.preparation_percentage == 100.0
    assert result.readiness_band == "ready_for_user_review"
    assert result.is_approval_probability is False
    assert result.disclaimer == READINESS_DISCLAIMER
    assert "NOT a probability" in result.disclaimer
    assert result.missing_fields == []
    assert result.missing_mandatory_documents == []
    assert result.remaining_steps == []
    assert "Documents (40.00/40)" in result.calculation_explanation
    assert "Fields (35.00/35)" in result.calculation_explanation


def test_readiness_0_percent_for_empty_profile_and_no_docs(schemes, reference_date):
    empty_profile = UserProfile(user_id="user-empty")
    result = ApplicationReadinessEngine().calculate(
        scheme=schemes["pm-kisan"],
        profile=empty_profile,
        documents=[],
        reference_date=reference_date,
    )

    assert result.preparation_percentage == 0.0
    assert result.readiness_band == "not_started"
    assert len(result.missing_mandatory_documents) == 3
    assert len(result.missing_fields) == len(schemes["pm-kisan"].required_application_fields)
    assert len(result.remaining_steps) > 0


def test_readiness_penalizes_consistency_errors_and_explains_math(
    schemes,
    eligible_farmer_profile,
    farmer_documents,
    reference_date,
):
    consistency_issue = ConsistencyFinding(
        finding_id="cns-1",
        field="full_name",
        documents_involved=["user_profile", "doc-id-001"],
        values_found={"user_profile": "Ramesh Kumar", "doc-id-001": "Suresh Kumar"},
        severity=ValidationSeverity.ERROR,
        message="Name mismatch.",
        recommended_action="Confirm legal name spelling.",
    )
    result = ApplicationReadinessEngine().calculate(
        scheme=schemes["pm-kisan"],
        profile=eligible_farmer_profile,
        documents=farmer_documents,
        consistency_findings=[consistency_issue],
        reference_date=reference_date,
    )

    # 40 + 35 + (0.5 * 15 = 7.5) + 10 = 92.5
    assert result.preparation_percentage == 92.5
    assert result.readiness_band == "nearly_ready"
    assert result.consistency_issue_count == 1
    assert any("full_name" in step for step in result.remaining_steps)
    total_from_breakdown = round(sum(c.weighted_points for c in result.component_breakdown), 2)
    assert total_from_breakdown == result.preparation_percentage
