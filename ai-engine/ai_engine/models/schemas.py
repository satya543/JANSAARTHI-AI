"""Pydantic v2 data models for the JANSAARTHI-AI engine."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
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
    rows: List[List[str]] = Field(default_factory=list)
    caption: Optional[str] = None


class PageContent(BaseModel):
    page_number: int = Field(..., ge=1)
    raw_text: str = ""
    cleaned_text: str = ""
    ocr_used: bool = False
    ocr_engine: Optional[str] = None
    language: LanguageCode = LanguageCode.EN
    tables: List[ExtractedTable] = Field(default_factory=list)


class DocumentMetadata(BaseModel):
    document_id: str
    file_name: str
    file_extension: str
    file_size_bytes: int = Field(..., ge=0)
    sha256_hash: str
    page_count: int = Field(..., ge=1)
    detected_language: LanguageCode = LanguageCode.EN
    document_type: DocumentType = DocumentType.OTHER
    title: Optional[str] = None
    notification_number: Optional[str] = None
    issued_date: Optional[str] = None
    effective_date: Optional[str] = None
    ministry_or_department: Optional[str] = None
    ocr_used: bool = False
    ocr_disclaimer: str = ""
    processed_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class ProcessedDocument(BaseModel):
    metadata: DocumentMetadata
    pages: List[PageContent] = Field(default_factory=list)
    full_cleaned_text: str = ""
    warnings: List[str] = Field(default_factory=list)


class DocumentChunk(BaseModel):
    chunk_id: str
    document_id: str
    source_name: str
    page_number: int = Field(..., ge=1)
    chunk_index: int = Field(..., ge=0)
    text: str
    section_heading: Optional[str] = None
    language: LanguageCode = LanguageCode.EN
    document_type: DocumentType = DocumentType.OTHER
    metadata: Dict[str, Any] = Field(default_factory=dict)


class Citation(BaseModel):
    """Citation structure aligned with docs/API_CONTRACT.md."""

    title: str
    source: str
    url: Optional[str] = None
    snippet: str
    page_number: int = Field(..., ge=1)
    document_id: Optional[str] = None
    score: Optional[float] = None


class EligibilityCondition(BaseModel):
    criterion: str
    value: str
    category: str = "general"
    page_number: Optional[int] = None
    evidence_snippet: Optional[str] = None


class MonetaryLimit(BaseModel):
    label: str
    amount_text: str
    amount_inr: Optional[float] = None
    page_number: Optional[int] = None


class ImportantDate(BaseModel):
    event: str
    date_text: str
    page_number: Optional[int] = None


class FormField(BaseModel):
    field_name: str
    field_type: str = "text"
    required: bool = True
    description: Optional[str] = None
    page_number: Optional[int] = None


class NotificationIntelligence(BaseModel):
    document_id: str
    title: Optional[str] = None
    document_type: DocumentType
    summary: str
    citizen_friendly_summary: str
    eligibility_conditions: List[EligibilityCondition] = Field(default_factory=list)
    required_documents: List[str] = Field(default_factory=list)
    deadlines: List[ImportantDate] = Field(default_factory=list)
    important_dates: List[ImportantDate] = Field(default_factory=list)
    monetary_limits: List[MonetaryLimit] = Field(default_factory=list)
    application_procedure: List[str] = Field(default_factory=list)
    form_fields: List[FormField] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class SupportingDocumentInfo(BaseModel):
    document_type: DocumentType
    consent_verified: bool
    extracted_fields: Dict[str, Any] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)
    ocr_disclaimer: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    language: LanguageCode = LanguageCode.EN
    documentId: Optional[str] = None
    schemeId: Optional[str] = None
    conversationId: Optional[str] = None
    explain_like_citizen: bool = False


class ChatResponse(BaseModel):
    reply: str
    official_statements: List[str] = Field(default_factory=list)
    ai_explanation: str = ""
    citations: List[Citation] = Field(default_factory=list)
    conversationId: str
    language: LanguageCode = LanguageCode.EN
    has_sufficient_evidence: bool = True
    has_contradictions: bool = False
    warnings: List[str] = Field(default_factory=list)


class ConversationMessage(BaseModel):
    role: str
    content: str
    language: LanguageCode = LanguageCode.EN
    citations: List[Citation] = Field(default_factory=list)
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class ConversationRecord(BaseModel):
    conversationId: str
    documentId: Optional[str] = None
    schemeId: Optional[str] = None
    messages: List[ConversationMessage] = Field(default_factory=list)
    updatedAt: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class AnalyzeDocumentRequest(BaseModel):
    documentId: str
    filePath: Optional[str] = None
    userConsent: bool = False
    targetLanguage: LanguageCode = LanguageCode.EN


class AnalyzeDocumentResponse(BaseModel):
    summary: str
    citizenSummary: str = ""
    extractedFields: Dict[str, Any] = Field(default_factory=dict)
    intelligence: Optional[NotificationIntelligence] = None
    warnings: List[str] = Field(default_factory=list)


class ContradictionItem(BaseModel):
    topic: str
    document_a_id: str
    document_a_statement: str
    document_a_page: Optional[int] = None
    document_b_id: str
    document_b_statement: str
    document_b_page: Optional[int] = None
    severity: str = "high"
    note: str = ""


class VersionComparisonItem(BaseModel):
    document_id: str
    file_name: str
    notification_number: Optional[str] = None
    issued_date: Optional[str] = None
    effective_date: Optional[str] = None
    uploaded_at: Optional[str] = None


class ComparisonRequest(BaseModel):
    documentIds: List[str] = Field(..., min_length=2)


class ComparisonResult(BaseModel):
    versions: List[VersionComparisonItem] = Field(default_factory=list)
    legal_applicability_notice: str
    added_requirements: List[str] = Field(default_factory=list)
    removed_requirements: List[str] = Field(default_factory=list)
    changed_monetary_limits: List[Dict[str, Any]] = Field(default_factory=list)
    changed_deadlines: List[Dict[str, Any]] = Field(default_factory=list)
    contradictions: List[ContradictionItem] = Field(default_factory=list)
    summary: str = ""


class DraftLetterRequest(BaseModel):
    schemeName: str
    applicantName: str = "[APPLICANT NAME]"
    applicantAddress: str = "[APPLICANT ADDRESS]"
    documentId: Optional[str] = None
    language: LanguageCode = LanguageCode.EN
    extraDetails: Dict[str, str] = Field(default_factory=dict)


class DraftLetterResponse(BaseModel):
    subject: str
    letter_body: str
    language: LanguageCode
    missing_fields: List[str] = Field(default_factory=list)
    disclaimer: str
