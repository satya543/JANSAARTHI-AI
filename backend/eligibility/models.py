"""Pydantic v2 and MongoDB-compatible schemas for JANSAARTHI-AI eligibility intelligence.

All models are designed for deterministic rule evaluation and safe serialization
across FastAPI, MongoDB, and the React/Vite frontend.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

ELIGIBILITY_DISCLAIMER = (
    "This assessment is generated deterministically from published scheme conditions "
    "for informational guidance only. It does NOT guarantee government approval. "
    "Final eligibility and approval are determined solely by the competent government authority."
)

READINESS_DISCLAIMER = (
    "Application preparation percentage measures completion of profile fields, documents, "
    "and consistency checks only. It is NOT a probability or prediction of government approval."
)

AUTO_SUBMISSION_DISCLAIMER = (
    "JANSAARTHI-AI prepares validated draft application payloads only. "
    "It never automatically submits government applications."
)


def utc_now() -> datetime:
    """Return a timezone-aware UTC timestamp."""
    return datetime.now(UTC)


class MongoCompatibleModel(BaseModel):
    """Base model offering clean JSON/dict serialization compatible with Supabase and document stores."""

    model_config = ConfigDict(
        populate_by_name=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    def to_record(self, id_field: str | None = None) -> dict[str, Any]:
        """Serialize to a JSON-compatible dictionary suitable for Supabase PostgreSQL JSONB/rows."""
        data = self.model_dump(mode="json", by_alias=False)
        if id_field and id_field in data and id_field != "id":
            data["id"] = data.pop(id_field)
        return data

    @classmethod
    def from_record(cls, record: dict[str, Any], id_field: str | None = None) -> Any:
        """Deserialize from a database record dict, mapping `id` back to `id_field`."""
        payload = dict(record)
        if id_field and "id" in payload and id_field not in payload:
            payload[id_field] = str(payload.pop("id"))
        return cls.model_validate(payload)

    def to_mongo_doc(self, id_field: str | None = None) -> dict[str, Any]:
        """Legacy alias retained for backward compatibility with existing callers."""
        data = self.model_dump(mode="json", by_alias=False)
        if id_field and id_field in data:
            data["_id"] = data.pop(id_field)
        return data

    @classmethod
    def from_mongo_doc(cls, doc: dict[str, Any], id_field: str | None = None) -> Any:
        """Legacy alias retained for backward compatibility with existing callers."""
        payload = dict(doc)
        if id_field and "_id" in payload and id_field not in payload:
            payload[id_field] = str(payload.pop("_id"))
        return cls.model_validate(payload)


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class EligibilityStatus(str, Enum):
    ELIGIBLE = "eligible"
    INELIGIBLE = "ineligible"
    INCOMPLETE = "incomplete"
    REQUIRES_REVIEW = "requires_review"


class ConditionOutcome(str, Enum):
    SATISFIED = "satisfied"
    UNSATISFIED = "unsatisfied"
    MISSING = "missing"
    REQUIRES_REVIEW = "requires_review"


class RuleOperator(str, Enum):
    EQ = "eq"
    NEQ = "neq"
    LT = "lt"
    LTE = "lte"
    GT = "gt"
    GTE = "gte"
    IN = "in"
    NOT_IN = "not_in"
    BETWEEN = "between"
    EXISTS = "exists"
    CONTAINS = "contains"
    BOOLEAN_IS = "boolean_is"
    AGE_BETWEEN = "age_between"
    ANY_OF = "any_of"
    ALL_OF = "all_of"


class RuleSeverity(str, Enum):
    MANDATORY = "mandatory"
    ADVISORY = "advisory"


class SourceStatus(str, Enum):
    VERIFIED = "verified"
    UNAVAILABLE = "unavailable"
    CONFLICTING = "conflicting"
    DRAFT = "draft"


class DocumentStatus(str, Enum):
    AVAILABLE = "available"
    MISSING = "missing"
    REQUIRES_REVIEW = "requires_review"
    EXPIRED = "expired"


class ComparisonAttributeStatus(str, Enum):
    IDENTICAL = "identical"
    DIFFERS = "differs"
    UNAVAILABLE = "unavailable"
    CONFLICTING = "conflicting"


class ValidationSeverity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


# ---------------------------------------------------------------------------
# Core Input Models: User Profile & Extracted Supporting Documents
# ---------------------------------------------------------------------------


class AddressInfo(MongoCompatibleModel):
    line1: str | None = None
    line2: str | None = None
    village_or_city: str | None = None
    district: str | None = None
    state: str | None = None
    pin_code: str | None = None


class BankDetails(MongoCompatibleModel):
    account_holder_name: str | None = None
    account_number_last4: str | None = Field(default=None, description="Masked last 4 digits only.")
    ifsc_code: str | None = None
    bank_name: str | None = None
    is_aadhaar_seeded: bool | None = None


class DisabilityInfo(MongoCompatibleModel):
    """Voluntarily supplied disability status. Never inferred if omitted."""

    voluntarily_supplied: bool = True
    has_disability: bool | None = None
    disability_type: str | None = None
    disability_percentage: float | None = Field(default=None, ge=0, le=100)
    udid_available: bool | None = None


class UserProfile(MongoCompatibleModel):
    """Normalized citizen profile for eligibility assessment and form validation.

    Optional fields default to None so the engine explicitly detects missing data
    rather than making unsafe assumptions.
    """

    user_id: str
    full_name: str | None = None
    date_of_birth: date | None = None
    age: int | None = Field(default=None, ge=0, le=125)
    gender: Literal["female", "male", "transgender", "other", "prefer_not_to_say"] | None = None
    annual_family_income_inr: float | None = Field(default=None, ge=0)
    state: str | None = None
    district: str | None = None
    residence_type: Literal["rural", "urban", "semi_urban"] | None = None
    occupation: str | None = None
    education_level: str | None = None
    currently_enrolled: bool | None = None
    social_category: Literal["general", "obc", "sc", "st", "ews", "other", "prefer_not_to_say"] | None = None
    marital_status: Literal["single", "married", "widowed", "divorced", "separated"] | None = None
    bpl_card_holder: bool | None = None
    owns_agricultural_land: bool | None = None
    land_holding_hectares: float | None = Field(default=None, ge=0)
    is_income_tax_payer: bool | None = None
    is_government_employee: bool | None = None
    is_pregnant_or_lactating: bool | None = None
    has_ration_card: bool | None = None
    family_size: int | None = Field(default=None, ge=1, le=50)
    mobile_number: str | None = None
    email: str | None = None
    pan_number: str | None = None
    aadhaar_last4: str | None = Field(
        default=None,
        description="Only last 4 digits should be stored; raw 12-digit Aadhaar is not persisted.",
    )
    address: AddressInfo | None = None
    bank_details: BankDetails | None = None
    disability: DisabilityInfo | None = Field(
        default=None,
        description="Optional and voluntarily supplied disability status.",
    )
    scheme_specific_attributes: dict[str, Any] = Field(default_factory=dict)
    consent_flags: dict[str, bool] = Field(default_factory=dict)
    updated_at: datetime = Field(default_factory=utc_now)


class ExtractedField(MongoCompatibleModel):
    """Structured field extracted from a supporting document (from AI service 24501A0575)."""

    field_name: str
    value: Any
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    source_page: int | None = Field(default=None, ge=1)
    needs_manual_verification: bool = False


class SupportingDocument(MongoCompatibleModel):
    """Metadata and extracted fields of a user-provided supporting document."""

    document_id: str
    document_type: str = Field(..., description="Normalized type key, e.g. income_certificate.")
    display_name: str | None = None
    issuer: str | None = None
    document_number_masked: str | None = None
    issue_date: date | None = None
    expiry_date: date | None = None
    verified_by_user: bool = False
    extraction_confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    extraction_failed: bool = False
    failure_reason: str | None = None
    extracted_fields: dict[str, Any] = Field(default_factory=dict)
    field_details: list[ExtractedField] = Field(default_factory=list)
    uploaded_at: datetime = Field(default_factory=utc_now)


# ---------------------------------------------------------------------------
# Scheme & Rule Definition Models
# ---------------------------------------------------------------------------


class EvidenceReference(MongoCompatibleModel):
    source_title: str
    source_url: str | None = None
    section_or_clause: str | None = None
    source_status: SourceStatus = SourceStatus.VERIFIED
    note: str | None = None


class EligibilityRule(MongoCompatibleModel):
    """Deterministic rule definition evaluated against a UserProfile."""

    rule_id: str
    label: str
    description: str
    field: str | None = Field(
        default=None,
        description="Dotted path in UserProfile, e.g. 'annual_family_income_inr' or 'disability.has_disability'.",
    )
    operator: RuleOperator
    value: Any = None
    severity: RuleSeverity = RuleSeverity.MANDATORY
    sub_rules: list[EligibilityRule] = Field(default_factory=list)
    missing_hint: str | None = None
    evidence: list[EvidenceReference] = Field(default_factory=list)
    applies_when: dict[str, Any] | None = Field(
        default=None,
        description="Optional precondition map; rule is skipped if preconditions are not met.",
    )


class DocumentRequirement(MongoCompatibleModel):
    document_type: str
    display_name: str
    description: str
    mandatory: bool = True
    accepted_alternatives: list[str] = Field(default_factory=list)
    issuing_authority: str | None = None
    max_validity_days: int | None = Field(default=None, gt=0)
    condition_note: str | None = None
    applies_if_field_equals: dict[str, Any] | None = Field(
        default=None,
        description="If provided, requirement applies only when profile matches all key/value pairs.",
    )
    applies_if_field_gte: dict[str, float] | None = None
    evidence: list[EvidenceReference] = Field(default_factory=list)


class SchemeBenefit(MongoCompatibleModel):
    benefit_type: Literal["cash_transfer", "subsidy", "scholarship", "insurance", "pension", "in_kind", "credit", "other"]
    summary: str
    amount_inr: float | None = Field(default=None, ge=0)
    frequency: str | None = None
    notes: str | None = None


class ApplicationWindow(MongoCompatibleModel):
    is_rolling: bool = False
    open_date: date | None = None
    close_date: date | None = None
    academic_or_fiscal_year: str | None = None
    status_note: str | None = None
    source_status: SourceStatus = SourceStatus.VERIFIED


class SchemeDefinition(MongoCompatibleModel):
    """Normalized government scheme definition compatible with MongoDB `schemes` collection."""

    scheme_id: str
    name: str
    short_name: str | None = None
    ministry_or_department: str
    government_level: Literal["central", "state", "joint"]
    category: str
    summary: str
    applicable_states: list[str] = Field(
        default_factory=list,
        description="Empty list or ['ALL'] denotes nationwide applicability.",
    )
    income_limit_inr: float | None = Field(default=None, ge=0)
    income_limit_note: str | None = None
    min_age: int | None = Field(default=None, ge=0)
    max_age: int | None = Field(default=None, le=125)
    benefits: list[SchemeBenefit] = Field(default_factory=list)
    application_window: ApplicationWindow = Field(default_factory=ApplicationWindow)
    application_procedure: list[str] = Field(default_factory=list)
    official_portal_url: str | None = None
    rules: list[EligibilityRule] = Field(default_factory=list)
    required_documents: list[DocumentRequirement] = Field(default_factory=list)
    required_application_fields: list[str] = Field(default_factory=list)
    source_references: list[EvidenceReference] = Field(default_factory=list)
    data_status: SourceStatus = SourceStatus.VERIFIED
    conflicting_fields: dict[str, str] = Field(default_factory=dict)
    unavailable_fields: list[str] = Field(default_factory=list)
    last_verified_date: date | None = None
    schema_version: str = "1.0.0"


# ---------------------------------------------------------------------------
# Phase 1: Eligibility Assessment Outputs
# ---------------------------------------------------------------------------


class RuleEvaluationDetail(MongoCompatibleModel):
    rule_id: str
    label: str
    field: str | None = None
    operator: RuleOperator
    expected_value: Any = None
    actual_value: Any = None
    outcome: ConditionOutcome
    severity: RuleSeverity
    explanation: str
    evaluation_mode: Literal["deterministic_rule"] = "deterministic_rule"
    evidence: list[EvidenceReference] = Field(default_factory=list)
    sub_results: list[RuleEvaluationDetail] = Field(default_factory=list)


class MissingInformationItem(MongoCompatibleModel):
    field: str
    rule_id: str
    label: str
    prompt: str
    severity: RuleSeverity


class ValidationIssue(MongoCompatibleModel):
    field: str
    code: str
    message: str
    severity: ValidationSeverity = ValidationSeverity.ERROR
    source: str = "profile"


class EligibilityAssessmentResult(MongoCompatibleModel):
    assessment_id: str
    user_id: str
    scheme_id: str
    scheme_name: str
    status: EligibilityStatus
    summary: str
    evaluation_mode: Literal["deterministic_rule"] = "deterministic_rule"
    satisfied_conditions: list[RuleEvaluationDetail] = Field(default_factory=list)
    unsatisfied_conditions: list[RuleEvaluationDetail] = Field(default_factory=list)
    missing_information: list[MissingInformationItem] = Field(default_factory=list)
    review_conditions: list[RuleEvaluationDetail] = Field(default_factory=list)
    validation_issues: list[ValidationIssue] = Field(default_factory=list)
    evidence_references: list[EvidenceReference] = Field(default_factory=list)
    rules_evaluated_count: int = 0
    disclaimer: str = ELIGIBILITY_DISCLAIMER
    assessed_at: datetime = Field(default_factory=utc_now)
    schema_version: str = "1.0.0"


# ---------------------------------------------------------------------------
# Phase 2: Scheme Comparison Outputs
# ---------------------------------------------------------------------------


class ComparisonAttributeRow(MongoCompatibleModel):
    attribute: str
    label: str
    status: ComparisonAttributeStatus
    values_by_scheme: dict[str, Any]
    notes: list[str] = Field(default_factory=list)


class SchemeComparisonResult(MongoCompatibleModel):
    comparison_id: str
    scheme_ids: list[str]
    scheme_names: dict[str, str]
    matrix: list[ComparisonAttributeRow]
    flagged_unavailable: dict[str, list[str]] = Field(default_factory=dict)
    flagged_conflicts: dict[str, dict[str, str]] = Field(default_factory=dict)
    user_eligibility_snapshot: dict[str, EligibilityStatus] | None = None
    disclaimer: str = ELIGIBILITY_DISCLAIMER
    compared_at: datetime = Field(default_factory=utc_now)
    schema_version: str = "1.0.0"


# ---------------------------------------------------------------------------
# Phase 3: Document Checklist Outputs
# ---------------------------------------------------------------------------


class ChecklistItem(MongoCompatibleModel):
    document_type: str
    display_name: str
    description: str
    mandatory: bool
    status: DocumentStatus
    matched_document_id: str | None = None
    matched_document_type: str | None = None
    accepted_alternatives: list[str] = Field(default_factory=list)
    issuing_authority: str | None = None
    condition_note: str | None = None
    review_reasons: list[str] = Field(default_factory=list)
    action_required: str | None = None
    evidence: list[EvidenceReference] = Field(default_factory=list)


class ChecklistExport(MongoCompatibleModel):
    """Downloadable checklist representations for frontend rendering and export."""

    filename_base: str
    generated_at: datetime = Field(default_factory=utc_now)
    markdown: str
    csv_content: str
    json_payload: dict[str, Any]


class DocumentChecklistResult(MongoCompatibleModel):
    checklist_id: str
    user_id: str
    scheme_id: str
    scheme_name: str
    mandatory_documents: list[ChecklistItem] = Field(default_factory=list)
    optional_documents: list[ChecklistItem] = Field(default_factory=list)
    available_documents: list[ChecklistItem] = Field(default_factory=list)
    missing_documents: list[ChecklistItem] = Field(default_factory=list)
    documents_requiring_review: list[ChecklistItem] = Field(default_factory=list)
    total_mandatory_count: int = 0
    satisfied_mandatory_count: int = 0
    export: ChecklistExport | None = None
    disclaimer: str = ELIGIBILITY_DISCLAIMER
    generated_at: datetime = Field(default_factory=utc_now)
    schema_version: str = "1.0.0"


# ---------------------------------------------------------------------------
# Phase 4: Application Readiness Outputs
# ---------------------------------------------------------------------------


class ReadinessComponentScore(MongoCompatibleModel):
    component: str
    label: str
    weight_percent: float
    completion_ratio: float = Field(ge=0.0, le=1.0)
    weighted_points: float
    completed_items: int
    total_items: int
    explanation: str


class ApplicationReadinessResult(MongoCompatibleModel):
    readiness_id: str
    user_id: str
    scheme_id: str
    scheme_name: str
    preparation_percentage: float = Field(ge=0.0, le=100.0)
    readiness_band: Literal["not_started", "early", "in_progress", "nearly_ready", "ready_for_user_review"]
    is_approval_probability: Literal[False] = False
    calculation_explanation: str
    component_breakdown: list[ReadinessComponentScore] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    missing_mandatory_documents: list[str] = Field(default_factory=list)
    consistency_issue_count: int = 0
    remaining_steps: list[str] = Field(default_factory=list)
    disclaimer: str = READINESS_DISCLAIMER
    calculated_at: datetime = Field(default_factory=utc_now)
    schema_version: str = "1.0.0"


# ---------------------------------------------------------------------------
# Phase 5: Application Form Validation & Draft Outputs
# ---------------------------------------------------------------------------


class ConsistencyFinding(MongoCompatibleModel):
    finding_id: str
    field: str
    documents_involved: list[str]
    values_found: dict[str, Any]
    severity: ValidationSeverity
    message: str
    recommended_action: str


class DraftApplicationPayload(MongoCompatibleModel):
    draft_id: str
    user_id: str
    scheme_id: str
    scheme_name: str
    application_fields: dict[str, Any]
    attached_document_ids: list[str]
    is_ready_for_user_review: bool
    auto_submitted: Literal[False] = False
    submission_allowed: Literal[False] = False
    official_portal_url: str | None = None
    notice: str = AUTO_SUBMISSION_DISCLAIMER
    created_at: datetime = Field(default_factory=utc_now)


class FormValidationResult(MongoCompatibleModel):
    validation_id: str
    user_id: str
    scheme_id: str
    scheme_name: str
    is_valid: bool
    missing_required_fields: list[str] = Field(default_factory=list)
    field_issues: list[ValidationIssue] = Field(default_factory=list)
    consistency_findings: list[ConsistencyFinding] = Field(default_factory=list)
    readiness_report: ApplicationReadinessResult | None = None
    draft_application: DraftApplicationPayload | None = None
    auto_submitted: Literal[False] = False
    disclaimer: str = AUTO_SUBMISSION_DISCLAIMER
    validated_at: datetime = Field(default_factory=utc_now)
    schema_version: str = "1.0.0"


# Resolve self-referencing EligibilityRule / RuleEvaluationDetail
EligibilityRule.model_rebuild()
RuleEvaluationDetail.model_rebuild()
