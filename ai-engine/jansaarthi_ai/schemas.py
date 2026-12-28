"""Pydantic v2 data contracts for the JANSAARTHI-AI intelligence layer."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


OCR_DISCLAIMER = (
    "OCR-extracted values are automated estimates and may contain recognition errors. "
    "Always verify sensitive details against the original official document."
)

CONSISTENCY_DISCLAIMER = (
    "This report provides preliminary cross-document consistency assistance only. "
    "It is NOT official identity authentication, verification, or fraud detection."
)

CONTRADICTION_DISCLAIMER = (
    "Legal applicability depends on official government circulars, jurisdiction, and effective dates. "
    "Do not assume the newest uploaded document automatically overrides prior notifications."
)

ELIGIBILITY_EXPLANATION_DISCLAIMER = (
    "Eligibility decisions are computed deterministically from published rules. "
    "AI explanations clarify those rules and NEVER decide statutory eligibility or guarantee approval."
)

COPILOT_DISCLAIMER = (
    "Smart Form Copilot drafts suggested values only. Sensitive fields require explicit user approval, "
    "and JANSAARTHI-AI never automatically submits government applications."
)


class LanguageCode(str, Enum):
    EN = "en"
    HI = "hi"
    TE = "te"


class ExplanationMode(str, Enum):
    OFFICIAL = "official"
    SIMPLE = "simple"
    STEP_BY_STEP = "step_by_step"
    PRACTICAL_EXAMPLES = "practical_examples"


class EmbeddingTaskType(str, Enum):
    RETRIEVAL_DOCUMENT = "RETRIEVAL_DOCUMENT"
    RETRIEVAL_QUERY = "RETRIEVAL_QUERY"


class ContradictionClassification(str, Enum):
    ACTUAL_CONTRADICTION = "actual_contradiction"
    POLICY_UPDATE = "policy_update"
    CLARIFICATION = "clarification"
    DIFFERENT_JURISDICTION = "different_jurisdiction"
    DIFFERENT_EFFECTIVE_PERIOD = "different_effective_period"


class ExtractedTable(BaseModel):
    page_number: int = Field(ge=1)
    rows: list[list[str]] = Field(default_factory=list)
    caption: str | None = None


class PageContent(BaseModel):
    page_number: int = Field(ge=1)
    raw_text: str = ""
    cleaned_text: str = ""
    language: LanguageCode = LanguageCode.EN
    ocr_used: bool = False
    ocr_engine: str | None = None
    tables: list[ExtractedTable] = Field(default_factory=list)
    unreadable_warning: bool = False


class DocumentMetadata(BaseModel):
    document_id: str
    file_name: str
    file_extension: str
    file_size_bytes: int = Field(ge=0)
    sha256_hash: str
    page_count: int = Field(ge=1)
    detected_language: LanguageCode = LanguageCode.EN
    document_type: str = "other"
    scheme_id: str | None = None
    version: str | None = None
    title: str | None = None
    notification_number: str | None = None
    issuing_authority: str | None = None
    jurisdiction: str | None = None
    publication_date: str | None = None
    effective_date: str | None = None
    source_url: str | None = None
    ocr_used: bool = False
    unreadable_pages: list[int] = Field(default_factory=list)
    ocr_disclaimer: str = OCR_DISCLAIMER
    processed_at: str = Field(default_factory=utc_now_iso)


class DocumentChunk(BaseModel):
    chunk_id: str
    document_id: str
    content_hash: str
    text: str
    page_number: int = Field(ge=1)
    chunk_index: int = Field(ge=0)
    language: LanguageCode = LanguageCode.EN
    scheme_id: str | None = None
    section_hint: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class EmbeddingRecord(BaseModel):
    entity_type: Literal["document_chunk", "scheme"]
    entity_id: str
    parent_id: str
    content_hash: str
    text: str
    embedding: list[float]
    embedding_model: str
    embedding_dim: int = 1024
    task_type: EmbeddingTaskType
    page_number: int | None = None
    language: LanguageCode = LanguageCode.EN
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: str = Field(default_factory=utc_now_iso)


class SearchMatch(BaseModel):
    entity_type: Literal["document_chunk", "scheme"]
    entity_id: str
    parent_id: str
    text: str
    similarity: float
    page_number: int | None = None
    language: LanguageCode = LanguageCode.EN
    metadata: dict[str, Any] = Field(default_factory=dict)


class ProcessedDocument(BaseModel):
    metadata: DocumentMetadata
    pages: list[PageContent] = Field(default_factory=list)
    chunks: list[DocumentChunk] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class Citation(BaseModel):
    title: str
    source_document_id: str
    page_number: int | None = None
    evidence_snippet: str
    score: float = Field(ge=0.0, le=1.0)
    source_url: str | None = None
    scheme_url: str | None = None
    notification_number: str | None = None


class RAGQueryRequest(BaseModel):
    query: str = Field(min_length=1)
    language: LanguageCode | None = None
    document_id: str | None = None
    scheme_id: str | None = None
    explanation_mode: ExplanationMode = ExplanationMode.SIMPLE
    provider: Literal["auto", "gemini", "groq"] = "auto"
    top_k: int = Field(default=5, ge=1, le=20)
    conversation_id: str | None = None
    filter_level: str | None = None
    filter_state: str | None = None
    filter_category: str | None = None


class RAGQueryResponse(BaseModel):
    answer: str
    official_statements: list[str] = Field(default_factory=list)
    explanation: str = ""
    explanation_mode: ExplanationMode = ExplanationMode.SIMPLE
    language: LanguageCode = LanguageCode.EN
    detected_query_language: LanguageCode = LanguageCode.EN
    citations: list[Citation] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    has_sufficient_evidence: bool = False
    safe_refusal_triggered: bool = False
    refusal_reason: str | None = None
    provider_used: str = "offline_extractive"
    model_used: str = "deterministic_extractive"
    conversation_id: str
    warnings: list[str] = Field(default_factory=list)
    retrieval_latency_ms: int = 0
    rerank_latency_ms: int = 0
    generation_latency_ms: int = 0
    reranker_model: str = "pair-interaction-cross-scorer-v1"
    grounding_status: str = "grounded"
    token_usage: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Phase 4: Document Intelligence (all 15 required fields + page provenance)
# ---------------------------------------------------------------------------


class ProvenancedField(BaseModel):
    value: Any
    page_number: int | None = Field(default=None, ge=1)
    evidence_snippet: str | None = None
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)


class ExtractedFormField(BaseModel):
    field_name: str
    label: str
    field_type: str = "text"
    required: bool = True
    sensitive: bool = False
    description: str | None = None
    page_number: int | None = None


class DocumentIntelligenceReport(BaseModel):
    document_id: str
    scheme_name: ProvenancedField | None = None
    eligibility: list[ProvenancedField] = Field(default_factory=list)
    age_restrictions: list[ProvenancedField] = Field(default_factory=list)
    income_limits: list[ProvenancedField] = Field(default_factory=list)
    benefits: list[ProvenancedField] = Field(default_factory=list)
    required_documents: list[ProvenancedField] = Field(default_factory=list)
    application_procedure: list[ProvenancedField] = Field(default_factory=list)
    important_dates: list[ProvenancedField] = Field(default_factory=list)
    deadlines: list[ProvenancedField] = Field(default_factory=list)
    monetary_amounts: list[ProvenancedField] = Field(default_factory=list)
    form_fields: list[ExtractedFormField] = Field(default_factory=list)
    issuing_authority: ProvenancedField | None = None
    notification_number: ProvenancedField | None = None
    publication_date: ProvenancedField | None = None
    effective_date: ProvenancedField | None = None
    summary: str = ""
    citizen_summary: str = ""
    warnings: list[str] = Field(default_factory=list)
    ocr_disclaimer: str = OCR_DISCLAIMER


# ---------------------------------------------------------------------------
# Phase 6: Government Document Contradiction Detector
# ---------------------------------------------------------------------------


class DocumentVersionSummary(BaseModel):
    document_id: str
    title: str | None = None
    version: str | None = None
    publication_date: str | None = None
    effective_date: str | None = None
    issuing_authority: str | None = None
    jurisdiction: str | None = None
    source_url: str | None = None


class ContradictionFinding(BaseModel):
    finding_id: str
    category: Literal[
        "eligibility_rules",
        "income_limit",
        "age_limit",
        "required_documents",
        "deadline",
        "benefits",
        "instructions",
    ]
    classification: ContradictionClassification
    document_a_id: str
    document_a_value: str
    document_a_page: int | None = None
    document_b_id: str
    document_b_value: str
    document_b_page: int | None = None
    severity: Literal["high", "medium", "low"] = "high"
    rationale: str


class ContradictionReport(BaseModel):
    report_id: str
    documents_compared: list[DocumentVersionSummary]
    findings: list[ContradictionFinding] = Field(default_factory=list)
    actual_contradictions_count: int = 0
    policy_updates_count: int = 0
    clarifications_count: int = 0
    jurisdiction_differences_count: int = 0
    effective_period_differences_count: int = 0
    summary: str = ""
    newest_auto_overrides: Literal[False] = False
    legal_disclaimer: str = CONTRADICTION_DISCLAIMER


# ---------------------------------------------------------------------------
# Phase 7: Smart Application Form Copilot
# ---------------------------------------------------------------------------


class CopilotFieldSuggestion(BaseModel):
    field_name: str
    label: str
    explanation: str
    required: bool = True
    sensitive: bool = False
    suggested_value: Any = None
    source: str | None = None
    requires_user_approval: bool = False
    approved_by_user: bool = False
    status: Literal["filled", "suggested_pending_approval", "missing", "inconsistent"]


class CopilotDraftResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    copilot_id: str
    scheme_id: str
    scheme_name: str
    field_suggestions: list[CopilotFieldSuggestion] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    inconsistent_fields: list[str] = Field(default_factory=list)
    pending_sensitive_approvals: list[str] = Field(default_factory=list)
    draft_answers: dict[str, Any] = Field(default_factory=dict)
    auto_submitted: Literal[False] = False
    submission_allowed: Literal[False] = False
    disclaimer: str = COPILOT_DISCLAIMER


# ---------------------------------------------------------------------------
# Phase 9: Document Consistency Assistant
# ---------------------------------------------------------------------------


class ConsistencyCheckIssue(BaseModel):
    field: str
    issue_type: Literal[
        "name_mismatch",
        "dob_inconsistency",
        "address_difference",
        "expired_date",
        "missing_field",
        "unreadable_scan",
        "conflicting_information",
    ]
    severity: Literal["error", "warning", "info"]
    documents_involved: list[str]
    masked_values: dict[str, str] = Field(default_factory=dict)
    message: str
    recommended_action: str


class DocumentConsistencyReport(BaseModel):
    report_id: str
    user_id: str
    issues: list[ConsistencyCheckIssue] = Field(default_factory=list)
    is_consistent: bool = True
    is_identity_authentication: Literal[False] = False
    is_fraud_detection: Literal[False] = False
    pii_minimized: Literal[True] = True
    disclaimer: str = CONSISTENCY_DISCLAIMER


# ---------------------------------------------------------------------------
# Phase 12: Voice Assistant
# ---------------------------------------------------------------------------


class VoiceQueryRequest(BaseModel):
    transcript: str | None = None
    audio_base64: str | None = None
    audio_mime_type: str | None = None
    preferred_language: LanguageCode | None = None
    document_id: str | None = None
    scheme_id: str | None = None
    explanation_mode: ExplanationMode = ExplanationMode.SIMPLE


class VoiceQueryResponse(BaseModel):
    transcript: str
    detected_language: LanguageCode
    answer_text: str
    spoken_text: str
    speech_locale: str
    voice_provider: str
    browser_speech_config: dict[str, Any]
    rag_response: RAGQueryResponse
    audio_base64: str | None = None
    blocking_core_chat: Literal[False] = False
