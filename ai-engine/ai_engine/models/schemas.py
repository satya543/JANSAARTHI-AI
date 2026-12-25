"""Pydantic v2 data models for the JANSAARTHI-AI engine."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class LanguageCode(str, Enum):
    EN = "en"
    HI = "hi"
    TE = "te"


class DocumentType(str, Enum):
    GOVERNMENT_NOTIFICATION = "government_notification"
    SCHEME_GUIDELINE = "scheme_guideline"
    APPLICATION_FORM = "application_form"
    AADHAAR = "aadhaar"
    PAN = "pan"
    INCOME_CERTIFICATE = "income_certificate"
    CASTE_CERTIFICATE = "caste_certificate"
    RATION_CARD = "ration_card"
    LAND_RECORD = "land_record"
    OTHER = "other"


class ExtractedTable(BaseModel):
    page_number: int = Field(..., ge=1)
    rows: list[list[str]] = Field(default_factory=list)
    caption: str | None = None


class PageContent(BaseModel):
    page_number: int = Field(..., ge=1)
    raw_text: str = ""
    cleaned_text: str = ""
    ocr_used: bool = False
    ocr_engine: str | None = None
    language: LanguageCode = LanguageCode.EN
    tables: list[ExtractedTable] = Field(default_factory=list)


class DocumentMetadata(BaseModel):
    document_id: str
    file_name: str
    file_extension: str
    file_size_bytes: int = Field(..., ge=0)
    sha256_hash: str
    page_count: int = Field(..., ge=1)
    detected_language: LanguageCode = LanguageCode.EN
    document_type: DocumentType = DocumentType.OTHER
    title: str | None = None
    notification_number: str | None = None
    issued_date: str | None = None
    effective_date: str | None = None
    ministry_or_department: str | None = None
    ocr_used: bool = False
    ocr_disclaimer: str = ""
    processed_at: str = Field(
        default_factory=lambda: datetime.now(UTC).isoformat()
    )


class ProcessedDocument(BaseModel):
    metadata: DocumentMetadata
    pages: list[PageContent] = Field(default_factory=list)
    full_cleaned_text: str = ""
    warnings: list[str] = Field(default_factory=list)


class DocumentChunk(BaseModel):
    chunk_id: str
    document_id: str
    source_name: str
    page_number: int = Field(..., ge=1)
    chunk_index: int = Field(..., ge=0)
    text: str
    section_heading: str | None = None
    language: LanguageCode = LanguageCode.EN
    document_type: DocumentType = DocumentType.OTHER
    metadata: dict[str, Any] = Field(default_factory=dict)


class Citation(BaseModel):
    """Citation structure aligned with docs/API_CONTRACT.md."""

    title: str
    source: str
    url: str | None = None
    snippet: str
    page_number: int = Field(..., ge=1)
    document_id: str | None = None
    score: float | None = None


class EligibilityCondition(BaseModel):
    criterion: str
    value: str
    category: str = "general"
    page_number: int | None = None
    evidence_snippet: str | None = None


class MonetaryLimit(BaseModel):
    label: str
    amount_text: str
    amount_inr: float | None = None
    page_number: int | None = None


class ImportantDate(BaseModel):
    event: str
    date_text: str
    page_number: int | None = None


class FormField(BaseModel):
    field_name: str
    field_type: str = "text"
    required: bool = True
    description: str | None = None
    page_number: int | None = None


class NotificationIntelligence(BaseModel):
    document_id: str
    title: str | None = None
    document_type: DocumentType
    summary: str
    citizen_friendly_summary: str
    eligibility_conditions: list[EligibilityCondition] = Field(default_factory=list)
    required_documents: list[str] = Field(default_factory=list)
    deadlines: list[ImportantDate] = Field(default_factory=list)
    important_dates: list[ImportantDate] = Field(default_factory=list)
    monetary_limits: list[MonetaryLimit] = Field(default_factory=list)
    application_procedure: list[str] = Field(default_factory=list)
    form_fields: list[FormField] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class SupportingDocumentInfo(BaseModel):
    document_type: DocumentType
    consent_verified: bool
    extracted_fields: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    ocr_disclaimer: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    language: LanguageCode = LanguageCode.EN
    documentId: str | None = None
    schemeId: str | None = None
    conversationId: str | None = None
    explain_like_citizen: bool = False


class ChatResponse(BaseModel):
    reply: str
    official_statements: list[str] = Field(default_factory=list)
    ai_explanation: str = ""
    citations: list[Citation] = Field(default_factory=list)
    conversationId: str
    language: LanguageCode = LanguageCode.EN
    has_sufficient_evidence: bool = True
    has_contradictions: bool = False
    warnings: list[str] = Field(default_factory=list)


class ConversationMessage(BaseModel):
    role: str
    content: str
    language: LanguageCode = LanguageCode.EN
    citations: list[Citation] = Field(default_factory=list)
    timestamp: str = Field(
        default_factory=lambda: datetime.now(UTC).isoformat()
    )


class ConversationRecord(BaseModel):
    conversationId: str
    documentId: str | None = None
    schemeId: str | None = None
    messages: list[ConversationMessage] = Field(default_factory=list)
    updatedAt: str = Field(
        default_factory=lambda: datetime.now(UTC).isoformat()
    )


class AnalyzeDocumentRequest(BaseModel):
    documentId: str
    filePath: str | None = None
    userConsent: bool = False
    targetLanguage: LanguageCode = LanguageCode.EN


class AnalyzeDocumentResponse(BaseModel):
    summary: str
    citizenSummary: str = ""
    extractedFields: dict[str, Any] = Field(default_factory=dict)
    intelligence: NotificationIntelligence | None = None
    warnings: list[str] = Field(default_factory=list)


class ContradictionItem(BaseModel):
    topic: str
    document_a_id: str
    document_a_statement: str
    document_a_page: int | None = None
    document_b_id: str
    document_b_statement: str
    document_b_page: int | None = None
    severity: str = "high"
    note: str = ""


class VersionComparisonItem(BaseModel):
    document_id: str
    file_name: str
    notification_number: str | None = None
    issued_date: str | None = None
    effective_date: str | None = None
    uploaded_at: str | None = None


class ComparisonRequest(BaseModel):
    documentIds: list[str] = Field(..., min_length=2)


class ComparisonResult(BaseModel):
    versions: list[VersionComparisonItem] = Field(default_factory=list)
    legal_applicability_notice: str
    added_requirements: list[str] = Field(default_factory=list)
    removed_requirements: list[str] = Field(default_factory=list)
    changed_monetary_limits: list[dict[str, Any]] = Field(default_factory=list)
    changed_deadlines: list[dict[str, Any]] = Field(default_factory=list)
    contradictions: list[ContradictionItem] = Field(default_factory=list)
    summary: str = ""


class DraftLetterRequest(BaseModel):
    schemeName: str
    applicantName: str = "[APPLICANT NAME]"
    applicantAddress: str = "[APPLICANT ADDRESS]"
    documentId: str | None = None
    language: LanguageCode = LanguageCode.EN
    extraDetails: dict[str, str] = Field(default_factory=dict)


class DraftLetterResponse(BaseModel):
    subject: str
    letter_body: str
    language: LanguageCode
    missing_fields: list[str] = Field(default_factory=list)
    disclaimer: str
