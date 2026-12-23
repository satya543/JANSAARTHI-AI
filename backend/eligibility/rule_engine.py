"""Deterministic rule-based eligibility assessment engine.

Principles:
- Published conditions are evaluated strictly deterministically.
- No LLM ever makes a final eligibility decision here.
- Missing user data is surfaced explicitly as `missing` / `incomplete`.
- Results never guarantee government approval.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from backend.eligibility.models import (
    ELIGIBILITY_DISCLAIMER,
    ConditionOutcome,
    EligibilityAssessmentResult,
    EligibilityRule,
    EligibilityStatus,
    EvidenceReference,
    MissingInformationItem,
    RuleEvaluationDetail,
    RuleOperator,
    RuleSeverity,
    SchemeDefinition,
    UserProfile,
    ValidationSeverity,
)
from backend.eligibility.validators import (
    get_profile_field,
    is_value_missing,
    normalize_state,
    normalize_text,
    validate_user_profile,
)


def _normalize_comparable(field_name: str | None, value: Any) -> Any:
    """Normalize state strings and generic text for deterministic comparisons."""
    if value is None:
        return None
    if isinstance(value, str):
        if field_name in {"state", "address.state"}:
            return normalize_state(value)
        return normalize_text(value)
    return value


def _to_float(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _preconditions_met(
    rule: EligibilityRule,
    profile: UserProfile,
    reference_date: date | None = None,
) -> bool:
    """Return True if a rule's optional `applies_when` preconditions are satisfied."""
    if not rule.applies_when:
        return True
    for field_path, expected in rule.applies_when.items():
        actual = get_profile_field(profile, field_path, reference_date=reference_date)
        if is_value_missing(actual):
            return False
        if isinstance(expected, list):
            norm_expected = [_normalize_comparable(field_path, item) for item in expected]
            if _normalize_comparable(field_path, actual) not in norm_expected:
                return False
        else:
            if _normalize_comparable(field_path, actual) != _normalize_comparable(
                field_path, expected
            ):
                return False
    return True


def evaluate_rule(
    rule: EligibilityRule,
    profile: UserProfile,
    reference_date: date | None = None,
) -> RuleEvaluationDetail:
    """Evaluate a single `EligibilityRule` deterministically against a `UserProfile`."""
    # Composite rules: ANY_OF / ALL_OF
    if rule.operator in {RuleOperator.ANY_OF, RuleOperator.ALL_OF}:
        if not rule.sub_rules:
            return RuleEvaluationDetail(
                rule_id=rule.rule_id,
                label=rule.label,
                field=rule.field,
                operator=rule.operator,
                expected_value=rule.value,
                actual_value=None,
                outcome=ConditionOutcome.REQUIRES_REVIEW,
                severity=rule.severity,
                explanation="Composite rule has no sub-rules configured; requires manual review.",
                evidence=list(rule.evidence),
            )

        sub_results = [
            evaluate_rule(sub, profile, reference_date=reference_date) for sub in rule.sub_rules
        ]
        outcomes = [sr.outcome for sr in sub_results]

        if rule.operator == RuleOperator.ALL_OF:
            if ConditionOutcome.UNSATISFIED in outcomes:
                outcome = ConditionOutcome.UNSATISFIED
                explanation = "One or more required sub-conditions were not satisfied."
            elif ConditionOutcome.MISSING in outcomes:
                outcome = ConditionOutcome.MISSING
                explanation = "One or more sub-conditions need additional information."
            elif ConditionOutcome.REQUIRES_REVIEW in outcomes:
                outcome = ConditionOutcome.REQUIRES_REVIEW
                explanation = "One or more sub-conditions require manual review."
            else:
                outcome = ConditionOutcome.SATISFIED
                explanation = "All composite sub-conditions were satisfied."
        else:  # ANY_OF
            if ConditionOutcome.SATISFIED in outcomes:
                outcome = ConditionOutcome.SATISFIED
                explanation = "At least one alternative sub-condition was satisfied."
            elif ConditionOutcome.MISSING in outcomes:
                outcome = ConditionOutcome.MISSING
                explanation = "Insufficient information to satisfy any alternative sub-condition."
            elif ConditionOutcome.REQUIRES_REVIEW in outcomes:
                outcome = ConditionOutcome.REQUIRES_REVIEW
                explanation = "Alternative sub-conditions require manual review."
            else:
                outcome = ConditionOutcome.UNSATISFIED
                explanation = "None of the alternative sub-conditions were satisfied."

        return RuleEvaluationDetail(
            rule_id=rule.rule_id,
            label=rule.label,
            field=rule.field,
            operator=rule.operator,
            expected_value=None,
            actual_value=None,
            outcome=outcome,
            severity=rule.severity,
            explanation=explanation,
            evidence=list(rule.evidence),
            sub_results=sub_results,
        )

    # Atomic rule requires field path
    if not rule.field:
        return RuleEvaluationDetail(
            rule_id=rule.rule_id,
            label=rule.label,
            field=None,
            operator=rule.operator,
            expected_value=rule.value,
            actual_value=None,
            outcome=ConditionOutcome.REQUIRES_REVIEW,
            severity=rule.severity,
            explanation="Rule definition is missing a target field; requires manual review.",
            evidence=list(rule.evidence),
        )

    actual = get_profile_field(profile, rule.field, reference_date=reference_date)

    # EXISTS operator treats absence as UNSATISFIED if expected True, else SATISFIED.
    if rule.operator == RuleOperator.EXISTS:
        present = not is_value_missing(actual)
        expected_present = True if rule.value is None else bool(rule.value)
        outcome = ConditionOutcome.SATISFIED if present == expected_present else ConditionOutcome.MISSING
        explanation = (
            f"Field '{rule.field}' is present."
            if present and expected_present
            else (
                f"Field '{rule.field}' is absent as expected."
                if not present and not expected_present
                else f"Required field '{rule.field}' is missing."
            )
        )
        return RuleEvaluationDetail(
            rule_id=rule.rule_id,
            label=rule.label,
            field=rule.field,
            operator=rule.operator,
            expected_value=expected_present,
            actual_value=present,
            outcome=outcome,
            severity=rule.severity,
            explanation=explanation,
            evidence=list(rule.evidence),
        )

    # All other operators report MISSING when value is not provided.
    if is_value_missing(actual):
        return RuleEvaluationDetail(
            rule_id=rule.rule_id,
            label=rule.label,
            field=rule.field,
            operator=rule.operator,
            expected_value=rule.value,
            actual_value=None,
            outcome=ConditionOutcome.MISSING,
            severity=rule.severity,
            explanation=rule.missing_hint or f"Missing required information for '{rule.field}'.",
            evidence=list(rule.evidence),
        )

    passed: bool | None = None
    explanation = ""

    op = rule.operator
    expected = rule.value

    if op == RuleOperator.EQ:
        passed = _normalize_comparable(rule.field, actual) == _normalize_comparable(
            rule.field, expected
        )
        explanation = (
            f"'{rule.field}' matches required value '{expected}'."
            if passed
            else f"'{rule.field}' is '{actual}', expected '{expected}'."
        )

    elif op == RuleOperator.NEQ:
        passed = _normalize_comparable(rule.field, actual) != _normalize_comparable(
            rule.field, expected
        )
        explanation = (
            f"'{rule.field}' ('{actual}') is not '{expected}'."
            if passed
            else f"'{rule.field}' is '{actual}', which is excluded."
        )

    elif op == RuleOperator.BOOLEAN_IS:
        if not isinstance(actual, bool):
            return RuleEvaluationDetail(
                rule_id=rule.rule_id,
                label=rule.label,
                field=rule.field,
                operator=op,
                expected_value=expected,
                actual_value=actual,
                outcome=ConditionOutcome.REQUIRES_REVIEW,
                severity=rule.severity,
                explanation=f"Expected boolean value for '{rule.field}', got '{actual}'.",
                evidence=list(rule.evidence),
            )
        expected_bool = bool(expected)
        passed = actual is expected_bool
        explanation = (
            f"'{rule.field}' is {actual}, matching required {expected_bool}."
            if passed
            else f"'{rule.field}' is {actual}, expected {expected_bool}."
        )

    elif op in {RuleOperator.LT, RuleOperator.LTE, RuleOperator.GT, RuleOperator.GTE}:
        actual_num = _to_float(actual)
        expected_num = _to_float(expected)
        if actual_num is None or expected_num is None:
            return RuleEvaluationDetail(
                rule_id=rule.rule_id,
                label=rule.label,
                field=rule.field,
                operator=op,
                expected_value=expected,
                actual_value=actual,
                outcome=ConditionOutcome.REQUIRES_REVIEW,
                severity=rule.severity,
                explanation=f"Cannot numerically compare '{rule.field}' ({actual}) against {expected}.",
                evidence=list(rule.evidence),
            )
        if op == RuleOperator.LT:
            passed = actual_num < expected_num
            symbol = "<"
        elif op == RuleOperator.LTE:
            passed = actual_num <= expected_num
            symbol = "<="
        elif op == RuleOperator.GT:
            passed = actual_num > expected_num
            symbol = ">"
        else:
            passed = actual_num >= expected_num
            symbol = ">="
        explanation = (
            f"'{rule.field}' value {actual_num:g} satisfies {symbol} {expected_num:g}."
            if passed
            else f"'{rule.field}' value {actual_num:g} does not satisfy {symbol} {expected_num:g}."
        )

    elif op in {RuleOperator.BETWEEN, RuleOperator.AGE_BETWEEN}:
        if not isinstance(expected, (list, tuple)) or len(expected) != 2:
            return RuleEvaluationDetail(
                rule_id=rule.rule_id,
                label=rule.label,
                field=rule.field,
                operator=op,
                expected_value=expected,
                actual_value=actual,
                outcome=ConditionOutcome.REQUIRES_REVIEW,
                severity=rule.severity,
                explanation="Range rule must define [min, max] bounds; requires manual review.",
                evidence=list(rule.evidence),
            )
        actual_num = _to_float(actual)
        low = _to_float(expected[0])
        high = _to_float(expected[1])
        if actual_num is None or (low is None and high is None):
            return RuleEvaluationDetail(
                rule_id=rule.rule_id,
                label=rule.label,
                field=rule.field,
                operator=op,
                expected_value=expected,
                actual_value=actual,
                outcome=ConditionOutcome.REQUIRES_REVIEW,
                severity=rule.severity,
                explanation=f"Cannot evaluate range check for '{rule.field}' ({actual}).",
                evidence=list(rule.evidence),
            )
        low_ok = True if low is None else actual_num >= low
        high_ok = True if high is None else actual_num <= high
        passed = low_ok and high_ok
        explanation = (
            f"'{rule.field}' value {actual_num:g} is within [{expected[0]}, {expected[1]}]."
            if passed
            else f"'{rule.field}' value {actual_num:g} is outside [{expected[0]}, {expected[1]}]."
        )

    elif op == RuleOperator.IN:
        if not isinstance(expected, (list, tuple, set)):
            expected_list = [expected]
        else:
            expected_list = list(expected)
        norm_expected = [_normalize_comparable(rule.field, item) for item in expected_list]
        norm_actual = _normalize_comparable(rule.field, actual)
        passed = norm_actual in norm_expected
        explanation = (
            f"'{rule.field}' ('{actual}') is among allowed values {expected_list}."
            if passed
            else f"'{rule.field}' ('{actual}') is not among allowed values {expected_list}."
        )

    elif op == RuleOperator.NOT_IN:
        if not isinstance(expected, (list, tuple, set)):
            expected_list = [expected]
        else:
            expected_list = list(expected)
        norm_expected = [_normalize_comparable(rule.field, item) for item in expected_list]
        norm_actual = _normalize_comparable(rule.field, actual)
        passed = norm_actual not in norm_expected
        explanation = (
            f"'{rule.field}' ('{actual}') is not in excluded values {expected_list}."
            if passed
            else f"'{rule.field}' ('{actual}') is in excluded values {expected_list}."
        )

    elif op == RuleOperator.CONTAINS:
        if isinstance(actual, (list, tuple, set)):
            norm_items = [_normalize_comparable(rule.field, item) for item in actual]
            passed = _normalize_comparable(rule.field, expected) in norm_items
        else:
            passed = normalize_text(expected) in normalize_text(actual)
        explanation = (
            f"'{rule.field}' contains '{expected}'."
            if passed
            else f"'{rule.field}' does not contain '{expected}'."
        )

    outcome = ConditionOutcome.SATISFIED if passed else ConditionOutcome.UNSATISFIED
    return RuleEvaluationDetail(
        rule_id=rule.rule_id,
        label=rule.label,
        field=rule.field,
        operator=op,
        expected_value=expected,
        actual_value=actual,
        outcome=outcome,
        severity=rule.severity,
        explanation=explanation,
        evidence=list(rule.evidence),
    )


def _collect_missing_items(detail: RuleEvaluationDetail, rule: EligibilityRule) -> list[MissingInformationItem]:
    """Flatten missing atomic fields including inside composite rules."""
    items: list[MissingInformationItem] = []
    if detail.sub_results and rule.sub_rules:
        sub_map = {sr.rule_id: sr for sr in rule.sub_rules}
        for sub_detail in detail.sub_results:
            sub_rule = sub_map.get(sub_detail.rule_id)
            if sub_rule:
                items.extend(_collect_missing_items(sub_detail, sub_rule))
        return items

    if detail.outcome == ConditionOutcome.MISSING and detail.field:
        items.append(
            MissingInformationItem(
                field=detail.field,
                rule_id=detail.rule_id,
                label=detail.label,
                prompt=rule.missing_hint or detail.explanation,
                severity=detail.severity,
            )
        )
    return items


def _dedupe_evidence(references: list[EvidenceReference]) -> list[EvidenceReference]:
    seen: set[tuple[str, str | None, str | None]] = set()
    unique: list[EvidenceReference] = []
    for ref in references:
        key = (ref.source_title, ref.source_url, ref.section_or_clause)
        if key not in seen:
            seen.add(key)
            unique.append(ref)
    return unique


class EligibilityEngine:
    """Deterministic eligibility evaluation engine for JANSAARTHI-AI."""

    def assess(
        self,
        profile: UserProfile,
        scheme: SchemeDefinition,
        reference_date: date | None = None,
    ) -> EligibilityAssessmentResult:
        """Evaluate a `UserProfile` deterministically against a `SchemeDefinition`."""
        ref_date = reference_date or date.today()
        validation_issues = validate_user_profile(profile, reference_date=ref_date)

        satisfied: list[RuleEvaluationDetail] = []
        unsatisfied: list[RuleEvaluationDetail] = []
        review: list[RuleEvaluationDetail] = []
        missing_items: list[MissingInformationItem] = []
        evidence_refs: list[EvidenceReference] = list(scheme.source_references)

        rules_to_evaluate = list(scheme.rules)
        has_state_rule = any(r.field in {"state", "address.state"} for r in rules_to_evaluate)

        # Enforce scheme-level state applicability deterministically if not already a rule.
        if (
            not has_state_rule
            and scheme.applicable_states
            and not any(s.upper() == "ALL" for s in scheme.applicable_states)
        ):
            rules_to_evaluate.insert(
                0,
                EligibilityRule(
                    rule_id=f"{scheme.scheme_id}-state-applicability",
                    label="Applicable state requirement",
                    description="Scheme is restricted to specific states/UTs.",
                    field="state",
                    operator=RuleOperator.IN,
                    value=list(scheme.applicable_states),
                    severity=RuleSeverity.MANDATORY,
                    missing_hint="Provide your state or union territory of residence.",
                    evidence=list(scheme.source_references),
                ),
            )

        evaluated_count = 0
        for rule in rules_to_evaluate:
            if not _preconditions_met(rule, profile, reference_date=ref_date):
                continue
            evaluated_count += 1
            detail = evaluate_rule(rule, profile, reference_date=ref_date)
            evidence_refs.extend(detail.evidence)

            if detail.outcome == ConditionOutcome.SATISFIED:
                satisfied.append(detail)
            elif detail.outcome == ConditionOutcome.UNSATISFIED:
                unsatisfied.append(detail)
            elif detail.outcome == ConditionOutcome.MISSING:
                missing_items.extend(_collect_missing_items(detail, rule))
                if detail.severity == RuleSeverity.MANDATORY:
                    # Also keep track via missing_items; don't double-count in unsatisfied.
                    pass
            elif detail.outcome == ConditionOutcome.REQUIRES_REVIEW:
                review.append(detail)

        # Check critical profile errors affecting evaluated fields
        has_blocking_validation_error = any(
            issue.severity == ValidationSeverity.ERROR for issue in validation_issues
        )

        mandatory_unsatisfied = [d for d in unsatisfied if d.severity == RuleSeverity.MANDATORY]
        mandatory_missing = [m for m in missing_items if m.severity == RuleSeverity.MANDATORY]
        mandatory_review = [d for d in review if d.severity == RuleSeverity.MANDATORY]

        if mandatory_unsatisfied:
            status = EligibilityStatus.INELIGIBLE
            summary = (
                f"Does not currently meet {len(mandatory_unsatisfied)} mandatory condition(s) "
                f"for {scheme.name}."
            )
        elif has_blocking_validation_error:
            status = EligibilityStatus.REQUIRES_REVIEW
            summary = (
                f"Profile contains validation error(s) that must be resolved before completing "
                f"eligibility assessment for {scheme.name}."
            )
        elif mandatory_missing:
            status = EligibilityStatus.INCOMPLETE
            summary = (
                f"Additional information is needed for {len(mandatory_missing)} mandatory "
                f"condition(s) to assess {scheme.name}."
            )
        elif mandatory_review:
            status = EligibilityStatus.REQUIRES_REVIEW
            summary = (
                f"{len(mandatory_review)} mandatory condition(s) require manual review "
                f"for {scheme.name}."
            )
        elif scheme.conflicting_fields:
            status = EligibilityStatus.REQUIRES_REVIEW
            summary = (
                f"All evaluated mandatory conditions for {scheme.name} are satisfied, "
                "but conflicting scheme metadata requires verification on the official portal."
            )
        else:
            status = EligibilityStatus.ELIGIBLE
            summary = (
                f"Appears to satisfy all {len(satisfied)} evaluated condition(s) "
                f"based on published criteria for {scheme.name} (subject to official verification)."
            )

        return EligibilityAssessmentResult(
            assessment_id=f"elig-{uuid.uuid4().hex[:12]}",
            user_id=profile.user_id,
            scheme_id=scheme.scheme_id,
            scheme_name=scheme.name,
            status=status,
            summary=summary,
            satisfied_conditions=satisfied,
            unsatisfied_conditions=unsatisfied,
            missing_information=missing_items,
            review_conditions=review,
            validation_issues=validation_issues,
            evidence_references=_dedupe_evidence(evidence_refs),
            rules_evaluated_count=evaluated_count,
            disclaimer=ELIGIBILITY_DISCLAIMER,
        )
