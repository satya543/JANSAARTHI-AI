"""Validation helpers for citizen profiles, Indian document formats, and field paths."""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from backend.eligibility.models import (
    UserProfile,
    ValidationIssue,
    ValidationSeverity,
)

# Standard Indian identifier and contact format patterns.
PAN_PATTERN = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")
IFSC_PATTERN = re.compile(r"^[A-Z]{4}0[A-Z0-9]{6}$")
PIN_CODE_PATTERN = re.compile(r"^[1-9][0-9]{5}$")
MOBILE_PATTERN = re.compile(r"^(?:\+91[\-\s]?)?[6-9][0-9]{9}$")
EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
LAST4_DIGITS_PATTERN = re.compile(r"^[0-9]{4}$")
RAW_AADHAAR_PATTERN = re.compile(r"^\d{4}\s?\d{4}\s?\d{4}$")

INDIAN_STATES_AND_UTS: frozenset[str] = frozenset(
    {
        "andhra pradesh",
        "arunachal pradesh",
        "assam",
        "bihar",
        "chhattisgarh",
        "goa",
        "gujarat",
        "haryana",
        "himachal pradesh",
        "jharkhand",
        "karnataka",
        "kerala",
        "madhya pradesh",
        "maharashtra",
        "manipur",
        "meghalaya",
        "mizoram",
        "nagaland",
        "odisha",
        "punjab",
        "rajasthan",
        "sikkim",
        "tamil nadu",
        "telangana",
        "tripura",
        "uttar pradesh",
        "uttarakhand",
        "west bengal",
        "andaman and nicobar islands",
        "chandigarh",
        "dadra and nagar haveli and daman and diu",
        "delhi",
        "jammu and kashmir",
        "ladakh",
        "lakshadweep",
        "puducherry",
    }
)

STATE_ALIASES: dict[str, str] = {
    "nct of delhi": "delhi",
    "new delhi": "delhi",
    "orissa": "odisha",
    "pondicherry": "puducherry",
    "uttaranchal": "uttarakhand",
    "j&k": "jammu and kashmir",
    "ap": "andhra pradesh",
    "ts": "telangana",
    "tn": "tamil nadu",
    "ka": "karnataka",
    "kl": "kerala",
    "mh": "maharashtra",
    "up": "uttar pradesh",
    "mp": "madhya pradesh",
    "wb": "west bengal",
    "gj": "gujarat",
    "rj": "rajasthan",
}

_SENTINEL = object()


def normalize_text(value: Any) -> str:
    """Normalize text for deterministic case-insensitive comparisons."""
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value).strip().lower())


def normalize_state(state: str | None) -> str | None:
    """Normalize Indian state/UT names and common aliases."""
    if not state:
        return None
    norm = normalize_text(state)
    return STATE_ALIASES.get(norm, norm)


def normalize_person_name(name: str | None) -> str:
    """Normalize person names by removing punctuation and collapsing whitespace."""
    if not name:
        return ""
    cleaned = re.sub(r"[^a-zA-Z0-9\s]", " ", name.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def compute_age(dob: date, reference_date: date | None = None) -> int:
    """Compute completed age in years on `reference_date` (defaults to today)."""
    ref = reference_date or date.today()
    years = ref.year - dob.year
    if (ref.month, ref.day) < (dob.month, dob.day):
        years -= 1
    return years


def get_profile_field(profile: UserProfile, field_path: str, reference_date: date | None = None) -> Any:
    """Safely retrieve a dotted field path from a `UserProfile`.

    Supports computed `age` from `date_of_birth` when `profile.age` is unset.
    Returns `None` when any segment is missing or unset.
    """
    if field_path == "age":
        if profile.age is not None:
            return profile.age
        if profile.date_of_birth is not None:
            return compute_age(profile.date_of_birth, reference_date=reference_date)
        return None

    parts = field_path.split(".")
    current: Any = profile
    for part in parts:
        if current is None:
            return None
        if isinstance(current, dict):
            current = current.get(part, _SENTINEL)
            if current is _SENTINEL:
                return None
        elif hasattr(current, part):
            current = getattr(current, part)
        else:
            return None
    return current


def is_value_missing(value: Any) -> bool:
    """Return True if a field value should be treated as missing."""
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    return bool(isinstance(value, (list, dict, tuple, set)) and len(value) == 0)


def validate_format(field_name: str, value: Any) -> ValidationIssue | None:
    """Validate format constraints for known Indian application fields."""
    if is_value_missing(value):
        return None

    text = str(value).strip()

    if field_name in {"pan_number", "pan"}:
        if not PAN_PATTERN.match(text.upper()):
            return ValidationIssue(
                field=field_name,
                code="invalid_pan_format",
                message="PAN must follow the 10-character format AAAAA9999A.",
                severity=ValidationSeverity.ERROR,
            )

    elif field_name in {"bank_details.ifsc_code", "ifsc_code"}:
        if not IFSC_PATTERN.match(text.upper()):
            return ValidationIssue(
                field=field_name,
                code="invalid_ifsc_format",
                message="IFSC code must be 11 characters: 4 letters, '0', then 6 alphanumeric characters.",
                severity=ValidationSeverity.ERROR,
            )

    elif field_name in {"address.pin_code", "pin_code"}:
        if not PIN_CODE_PATTERN.match(text):
            return ValidationIssue(
                field=field_name,
                code="invalid_pin_code",
                message="PIN code must be a 6-digit number not starting with 0.",
                severity=ValidationSeverity.ERROR,
            )

    elif field_name in {"mobile_number", "phone"}:
        if not MOBILE_PATTERN.match(text):
            return ValidationIssue(
                field=field_name,
                code="invalid_mobile_format",
                message="Mobile number must be a valid 10-digit Indian number (optional +91 prefix).",
                severity=ValidationSeverity.ERROR,
            )

    elif field_name == "email":
        if not EMAIL_PATTERN.match(text):
            return ValidationIssue(
                field=field_name,
                code="invalid_email_format",
                message="Email address is not in a valid format.",
                severity=ValidationSeverity.ERROR,
            )

    elif field_name in {"aadhaar_last4", "bank_details.account_number_last4"}:
        if RAW_AADHAAR_PATTERN.match(text):
            return ValidationIssue(
                field=field_name,
                code="raw_identifier_not_allowed",
                message="Store only the last 4 digits instead of a full 12-digit identifier.",
                severity=ValidationSeverity.ERROR,
            )
        if not LAST4_DIGITS_PATTERN.match(text):
            return ValidationIssue(
                field=field_name,
                code="invalid_last4_format",
                message="Must contain exactly 4 numeric digits.",
                severity=ValidationSeverity.ERROR,
            )

    elif field_name == "annual_family_income_inr":
        try:
            income = float(value)
        except (TypeError, ValueError):
            return ValidationIssue(
                field=field_name,
                code="invalid_income_value",
                message="Annual family income must be a numeric value in INR.",
                severity=ValidationSeverity.ERROR,
            )
        if income < 0:
            return ValidationIssue(
                field=field_name,
                code="negative_income",
                message="Annual family income cannot be negative.",
                severity=ValidationSeverity.ERROR,
            )

    elif field_name == "state":
        norm = normalize_state(text)
        if norm not in INDIAN_STATES_AND_UTS:
            return ValidationIssue(
                field=field_name,
                code="unrecognized_state",
                message=f"State or UT '{text}' is not in the standard Indian states/UTs list.",
                severity=ValidationSeverity.WARNING,
            )

    return None


def validate_user_profile(
    profile: UserProfile,
    reference_date: date | None = None,
) -> list[ValidationIssue]:
    """Validate logical consistency and format rules on a `UserProfile`."""
    ref = reference_date or date.today()
    issues: list[ValidationIssue] = []

    if profile.date_of_birth is not None:
        if profile.date_of_birth > ref:
            issues.append(
                ValidationIssue(
                    field="date_of_birth",
                    code="future_date_of_birth",
                    message="Date of birth cannot be in the future.",
                    severity=ValidationSeverity.ERROR,
                )
            )
        else:
            computed = compute_age(profile.date_of_birth, reference_date=ref)
            if computed > 125:
                issues.append(
                    ValidationIssue(
                        field="date_of_birth",
                        code="implausible_age",
                        message=f"Date of birth implies age {computed}, which exceeds 125 years.",
                        severity=ValidationSeverity.ERROR,
                    )
                )
            if profile.age is not None and abs(profile.age - computed) > 0:
                issues.append(
                    ValidationIssue(
                        field="age",
                        code="age_dob_mismatch",
                        message=(
                            f"Provided age ({profile.age}) does not match date of birth "
                            f"(computed age {computed})."
                        ),
                        severity=ValidationSeverity.ERROR,
                    )
                )

    # Known format checks
    format_fields = [
        ("pan_number", profile.pan_number),
        ("mobile_number", profile.mobile_number),
        ("email", profile.email),
        ("aadhaar_last4", profile.aadhaar_last4),
        ("annual_family_income_inr", profile.annual_family_income_inr),
        ("state", profile.state),
    ]
    if profile.address is not None:
        format_fields.append(("address.pin_code", profile.address.pin_code))
    if profile.bank_details is not None:
        format_fields.append(("bank_details.ifsc_code", profile.bank_details.ifsc_code))
        format_fields.append(
            ("bank_details.account_number_last4", profile.bank_details.account_number_last4)
        )

    for fname, val in format_fields:
        issue = validate_format(fname, val)
        if issue is not None:
            issues.append(issue)

    # Voluntary disability consistency checks
    if profile.disability is not None:
        if (
            profile.disability.has_disability is False
            and profile.disability.disability_percentage
            and profile.disability.disability_percentage > 0
        ):
            issues.append(
                ValidationIssue(
                    field="disability.disability_percentage",
                    code="disability_status_conflict",
                    message=(
                        "Disability percentage is positive while has_disability is set to false. "
                        "Please review this voluntarily supplied information."
                    ),
                    severity=ValidationSeverity.WARNING,
                )
            )
        if (
            profile.disability.has_disability is True
            and profile.disability.disability_percentage is None
        ):
            issues.append(
                ValidationIssue(
                    field="disability.disability_percentage",
                    code="missing_disability_percentage",
                    message=(
                        "Disability percentage may be required for disability-specific schemes."
                    ),
                    severity=ValidationSeverity.INFO,
                )
            )

    # Land holding consistency
    if profile.owns_agricultural_land is False and (
        profile.land_holding_hectares is not None and profile.land_holding_hectares > 0
    ):
        issues.append(
            ValidationIssue(
                field="land_holding_hectares",
                code="land_ownership_conflict",
                message="Land holding area is greater than zero while owns_agricultural_land is false.",
                severity=ValidationSeverity.WARNING,
            )
        )

    return issues
