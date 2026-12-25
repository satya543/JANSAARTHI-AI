"""JANSAARTHI-AI eligibility intelligence, comparison, checklist, readiness, and validation package."""

from backend.eligibility.checklist import DocumentChecklistEngine
from backend.eligibility.comparison import SchemeComparisonEngine
from backend.eligibility.form_validation import ApplicationFormValidator
from backend.eligibility.models import (
    AUTO_SUBMISSION_DISCLAIMER,
    ELIGIBILITY_DISCLAIMER,
    READINESS_DISCLAIMER,
    ApplicationReadinessResult,
    DocumentChecklistResult,
    EligibilityAssessmentResult,
    EligibilityRule,
    EligibilityStatus,
    FormValidationResult,
    SchemeComparisonResult,
    SchemeDefinition,
    SupportingDocument,
    UserProfile,
)
from backend.eligibility.readiness import ApplicationReadinessEngine
from backend.eligibility.rule_engine import EligibilityEngine, evaluate_rule
from backend.eligibility.schemes_catalog import (
    REFERENCE_SCHEMES,
    build_reference_schemes,
    get_scheme_by_id,
    load_scheme_from_mongo,
)

__all__ = [
    "AUTO_SUBMISSION_DISCLAIMER",
    "ELIGIBILITY_DISCLAIMER",
    "READINESS_DISCLAIMER",
    "REFERENCE_SCHEMES",
    "ApplicationFormValidator",
    "ApplicationReadinessEngine",
    "ApplicationReadinessResult",
    "DocumentChecklistEngine",
    "DocumentChecklistResult",
    "EligibilityAssessmentResult",
    "EligibilityEngine",
    "EligibilityRule",
    "EligibilityStatus",
    "FormValidationResult",
    "SchemeComparisonEngine",
    "SchemeComparisonResult",
    "SchemeDefinition",
    "SupportingDocument",
    "UserProfile",
    "build_reference_schemes",
    "evaluate_rule",
    "get_scheme_by_id",
    "load_scheme_from_mongo",
]
