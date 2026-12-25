"""Tests for the deterministic rule-based eligibility engine."""

from __future__ import annotations

from datetime import date

import pytest

from backend.eligibility.models import (
    ELIGIBILITY_DISCLAIMER,
    ConditionOutcome,
    DisabilityInfo,
    EligibilityRule,
    EligibilityStatus,
    RuleOperator,
    RuleSeverity,
    SchemeDefinition,
    UserProfile,
)
from backend.eligibility.rule_engine import EligibilityEngine, evaluate_rule
from backend.eligibility.schemes_catalog import (
    load_scheme_from_mongo,
    load_scheme_from_record,
)


def test_pm_kisan_eligible_farmer(eligible_farmer_profile, schemes, reference_date):
    engine = EligibilityEngine()
    result = engine.assess(
        profile=eligible_farmer_profile,
        scheme=schemes["pm-kisan"],
        reference_date=reference_date,
    )

    assert result.status == EligibilityStatus.ELIGIBLE
    assert result.evaluation_mode == "deterministic_rule"
    assert result.disclaimer == ELIGIBILITY_DISCLAIMER
    assert "does NOT guarantee" in result.disclaimer
    assert len(result.unsatisfied_conditions) == 0
    assert len(result.missing_information) == 0
    assert len(result.satisfied_conditions) == 5
    assert len(result.evidence_references) >= 1


def test_pm_kisan_ineligible_income_tax_payer(eligible_farmer_profile, schemes, reference_date):
    profile = eligible_farmer_profile.model_copy(update={"is_income_tax_payer": True})
    result = EligibilityEngine().assess(profile=profile, scheme=schemes["pm-kisan"], reference_date=reference_date)

    assert result.status == EligibilityStatus.INELIGIBLE
    unsatisfied_ids = {d.rule_id for d in result.unsatisfied_conditions}
    assert "pmk-no-tax" in unsatisfied_ids


def test_pm_kisan_missing_information_detected(schemes, reference_date):
    sparse_profile = UserProfile(user_id="user-sparse-001", state="Andhra Pradesh")
    result = EligibilityEngine().assess(
        profile=sparse_profile,
        scheme=schemes["pm-kisan"],
        reference_date=reference_date,
    )

    assert result.status == EligibilityStatus.INCOMPLETE
    missing_fields = {m.field for m in result.missing_information}
    assert {"age", "owns_agricultural_land", "is_income_tax_payer", "is_government_employee"}.issubset(
        missing_fields
    )


def test_boundary_conditions_age_and_income(student_profile, schemes, reference_date):
    # Income exactly at 250000 passes LTE rule; scheme has conflicting close_date metadata -> REQUIRES_REVIEW
    result_boundary = EligibilityEngine().assess(
        profile=student_profile,
        scheme=schemes["nsp-post-matric-scholarship"],
        reference_date=reference_date,
    )
    satisfied_ids = {d.rule_id for d in result_boundary.satisfied_conditions}
    assert "nsp-income" in satisfied_ids
    assert "nsp-age" in satisfied_ids
    assert result_boundary.status == EligibilityStatus.REQUIRES_REVIEW

    # 1 INR over boundary fails deterministically
    over_income = student_profile.model_copy(update={"annual_family_income_inr": 250001})
    result_over = EligibilityEngine().assess(
        profile=over_income,
        scheme=schemes["nsp-post-matric-scholarship"],
        reference_date=reference_date,
    )
    assert result_over.status == EligibilityStatus.INELIGIBLE
    assert any(d.rule_id == "nsp-income" for d in result_over.unsatisfied_conditions)

    # Age boundary: turns 18 on exact reference date vs one day later
    just_18 = UserProfile(
        user_id="user-age-18",
        date_of_birth=date(reference_date.year - 18, reference_date.month, reference_date.day),
        owns_agricultural_land=True,
        is_income_tax_payer=False,
        is_government_employee=False,
    )
    assert (
        EligibilityEngine()
        .assess(just_18, schemes["pm-kisan"], reference_date=reference_date)
        .status
        == EligibilityStatus.ELIGIBLE
    )

    still_17 = UserProfile(
        user_id="user-age-17",
        date_of_birth=date(reference_date.year - 18, reference_date.month, reference_date.day + 1),
        owns_agricultural_land=True,
        is_income_tax_payer=False,
        is_government_employee=False,
    )
    assert (
        EligibilityEngine()
        .assess(still_17, schemes["pm-kisan"], reference_date=reference_date)
        .status
        == EligibilityStatus.INELIGIBLE
    )


def test_disability_voluntary_omission_is_incomplete(schemes, reference_date):
    profile = UserProfile(
        user_id="user-no-disability-disclosed",
        date_of_birth=date(1992, 1, 1),
        bpl_card_holder=True,
        disability=None,
    )
    result = EligibilityEngine().assess(
        profile=profile,
        scheme=schemes["divyangjan-disability-pension"],
        reference_date=reference_date,
    )
    assert result.status == EligibilityStatus.INCOMPLETE
    missing_fields = {m.field for m in result.missing_information}
    assert "disability.has_disability" in missing_fields
    assert "disability.disability_percentage" in missing_fields


def test_disability_boundary_80_vs_79(disability_profile, schemes, reference_date):
    result_80 = EligibilityEngine().assess(
        disability_profile,
        schemes["divyangjan-disability-pension"],
        reference_date=reference_date,
    )
    assert result_80.status == EligibilityStatus.ELIGIBLE

    profile_79 = disability_profile.model_copy(
        update={
            "disability": DisabilityInfo(
                voluntarily_supplied=True,
                has_disability=True,
                disability_percentage=79.9,
            )
        }
    )
    result_79 = EligibilityEngine().assess(
        profile_79,
        schemes["divyangjan-disability-pension"],
        reference_date=reference_date,
    )
    assert result_79.status == EligibilityStatus.INELIGIBLE


def test_state_restriction_and_alias_normalization(eligible_farmer_profile, schemes, reference_date):
    ap_alias_profile = eligible_farmer_profile.model_copy(update={"state": "AP"})
    result_ap = EligibilityEngine().assess(
        ap_alias_profile,
        schemes["ap-annadata-state-support"],
        reference_date=reference_date,
    )
    assert result_ap.status == EligibilityStatus.ELIGIBLE

    tn_profile = eligible_farmer_profile.model_copy(update={"state": "Tamil Nadu"})
    result_tn = EligibilityEngine().assess(
        tn_profile,
        schemes["ap-annadata-state-support"],
        reference_date=reference_date,
    )
    assert result_tn.status == EligibilityStatus.INELIGIBLE
    assert any(d.rule_id == "apfs-state" for d in result_tn.unsatisfied_conditions)


@pytest.mark.parametrize(
    ("operator", "field", "expected", "profile_kwargs", "outcome"),
    [
        (RuleOperator.NEQ, "state", "Delhi", {"state": "Kerala"}, ConditionOutcome.SATISFIED),
        (RuleOperator.LT, "annual_family_income_inr", 100000, {"annual_family_income_inr": 99999}, ConditionOutcome.SATISFIED),
        (RuleOperator.GT, "family_size", 3, {"family_size": 3}, ConditionOutcome.UNSATISFIED),
        (RuleOperator.NOT_IN, "social_category", ["general"], {"social_category": "sc"}, ConditionOutcome.SATISFIED),
        (RuleOperator.EXISTS, "email", True, {"email": "a@b.co"}, ConditionOutcome.SATISFIED),
        (RuleOperator.EXISTS, "email", True, {}, ConditionOutcome.MISSING),
        (RuleOperator.CONTAINS, "occupation", "agri", {"occupation": "marginal agriculture"}, ConditionOutcome.SATISFIED),
        (RuleOperator.BETWEEN, "land_holding_hectares", [0.5, 2.0], {"land_holding_hectares": 2.0}, ConditionOutcome.SATISFIED),
    ],
)
def test_individual_rule_operators(operator, field, expected, profile_kwargs, outcome, reference_date):
    rule = EligibilityRule(
        rule_id="op-test",
        label="Operator test",
        description="Parameterized rule check",
        field=field,
        operator=operator,
        value=expected,
    )
    profile = UserProfile(user_id="u-op", **profile_kwargs)
    detail = evaluate_rule(rule, profile, reference_date=reference_date)
    assert detail.outcome == outcome


def test_composite_any_of_and_all_of_rules(reference_date):
    any_of_rule = EligibilityRule(
        rule_id="comp-any",
        label="BPL or low income",
        description="Either BPL card holder or income <= 100000",
        operator=RuleOperator.ANY_OF,
        sub_rules=[
            EligibilityRule(
                rule_id="sub-bpl",
                label="BPL",
                description="BPL card",
                field="bpl_card_holder",
                operator=RuleOperator.BOOLEAN_IS,
                value=True,
            ),
            EligibilityRule(
                rule_id="sub-inc",
                label="Low income",
                description="<= 100000",
                field="annual_family_income_inr",
                operator=RuleOperator.LTE,
                value=100000,
            ),
        ],
    )
    assert (
        evaluate_rule(
            any_of_rule,
            UserProfile(user_id="u1", bpl_card_holder=False, annual_family_income_inr=80000),
            reference_date=reference_date,
        ).outcome
        == ConditionOutcome.SATISFIED
    )
    assert (
        evaluate_rule(
            any_of_rule,
            UserProfile(user_id="u2", bpl_card_holder=False, annual_family_income_inr=300000),
            reference_date=reference_date,
        ).outcome
        == ConditionOutcome.UNSATISFIED
    )

    all_of_rule = any_of_rule.model_copy(update={"rule_id": "comp-all", "operator": RuleOperator.ALL_OF})
    assert (
        evaluate_rule(
            all_of_rule,
            UserProfile(user_id="u3", bpl_card_holder=True, annual_family_income_inr=250000),
            reference_date=reference_date,
        ).outcome
        == ConditionOutcome.UNSATISFIED
    )


def test_precondition_skipped_when_not_applicable(reference_date):
    scheme = SchemeDefinition(
        scheme_id="conditional-test",
        name="Conditional Scheme",
        ministry_or_department="Test Ministry",
        government_level="central",
        category="test",
        summary="Tests conditional rule skipping.",
        rules=[
            EligibilityRule(
                rule_id="student-only-rule",
                label="Student age",
                description="Only checked if occupation is student.",
                field="age",
                operator=RuleOperator.LTE,
                value=25,
                severity=RuleSeverity.MANDATORY,
                applies_when={"occupation": "student"},
            )
        ],
    )
    farmer = UserProfile(user_id="u-f", occupation="farmer", age=55)
    result = EligibilityEngine().assess(farmer, scheme, reference_date=reference_date)
    assert result.rules_evaluated_count == 0
    assert result.status == EligibilityStatus.ELIGIBLE


def test_mongodb_round_trip_serialization(eligible_farmer_profile, schemes, reference_date):
    scheme = schemes["pm-kisan"]
    mongo_scheme_doc = scheme.to_mongo_doc(id_field="scheme_id")
    assert mongo_scheme_doc["_id"] == "pm-kisan"
    assert "scheme_id" not in mongo_scheme_doc

    restored_scheme = load_scheme_from_mongo(mongo_scheme_doc)
    assert restored_scheme.scheme_id == "pm-kisan"
    assert len(restored_scheme.rules) == len(scheme.rules)

    result = EligibilityEngine().assess(eligible_farmer_profile, restored_scheme, reference_date=reference_date)
    mongo_result = result.to_mongo_doc(id_field="assessment_id")
    assert "_id" in mongo_result
    assert mongo_result["status"] == "eligible"

    supabase_row = scheme.to_record(id_field="scheme_id")
    assert supabase_row["id"] == "pm-kisan"
    assert "scheme_id" not in supabase_row
    restored_from_supabase = load_scheme_from_record(supabase_row)
    assert restored_from_supabase.scheme_id == "pm-kisan"
