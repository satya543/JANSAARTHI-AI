"""Tests for the normalized scheme comparison engine."""

from __future__ import annotations

import pytest

from backend.eligibility.comparison import SchemeComparisonEngine
from backend.eligibility.models import ComparisonAttributeStatus, EligibilityStatus


def test_compare_two_schemes_matrix_and_flags(schemes, eligible_farmer_profile, reference_date):
    engine = SchemeComparisonEngine()
    result = engine.compare(
        schemes=[schemes["pm-kisan"], schemes["nsp-post-matric-scholarship"]],
        user_profile=eligible_farmer_profile,
        reference_date=reference_date,
    )

    attrs = {row.attribute: row for row in result.matrix}
    expected_attrs = {
        "eligibility_conditions",
        "income_limits",
        "age_restrictions",
        "benefits",
        "required_documents",
        "application_dates",
        "state_restrictions",
        "application_procedures",
    }
    assert expected_attrs == set(attrs.keys())

    # NSP has conflicting close_date -> flagged CONFLICTING
    assert attrs["application_dates"].status == ComparisonAttributeStatus.CONFLICTING
    assert "nsp-post-matric-scholarship" in result.flagged_conflicts

    # NSP has unavailable exact benefit amount -> flagged UNAVAILABLE
    assert attrs["benefits"].status == ComparisonAttributeStatus.UNAVAILABLE
    assert "benefits.exact_amount_inr" in result.flagged_unavailable["nsp-post-matric-scholarship"]

    # Both schemes are nationwide -> IDENTICAL
    assert attrs["state_restrictions"].status == ComparisonAttributeStatus.IDENTICAL

    # User eligibility snapshot included
    assert result.user_eligibility_snapshot is not None
    assert result.user_eligibility_snapshot["pm-kisan"] == EligibilityStatus.ELIGIBLE


def test_compare_flags_unavailable_portal_url(schemes):
    engine = SchemeComparisonEngine()
    result = engine.compare(
        schemes=[schemes["pm-kisan"], schemes["ap-annadata-state-support"]],
    )
    assert "official_portal_url" in result.flagged_unavailable["ap-annadata-state-support"]
    attrs = {row.attribute: row for row in result.matrix}
    assert attrs["state_restrictions"].status == ComparisonAttributeStatus.DIFFERS


def test_compare_rejects_fewer_than_two_or_duplicates(schemes):
    engine = SchemeComparisonEngine()
    with pytest.raises(ValueError, match="At least two"):
        engine.compare([schemes["pm-kisan"]])

    with pytest.raises(ValueError, match="Duplicate"):
        engine.compare([schemes["pm-kisan"], schemes["pm-kisan"]])
