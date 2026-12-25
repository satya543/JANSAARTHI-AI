"""Clean Python service functions for JANSAARTHI-AI integration (24501A05B6, 24501A0581, 24501A0580)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from ai_engine.config import AIEngineConfig, get_config
from ai_engine.intelligence.comparator import compare_documents
from ai_engine.intelligence.draft_letter import generate_draft_application_letter
from ai_engine.intelligence.extractor_intelligence import (
    extract_notification_intelligence,
    extract_supporting_document_info,
)
from ai_engine.models.schemas import (
    AnalyzeDocumentRequest,
    AnalyzeDocumentResponse,
    ChatRequest,
    ChatResponse,
    ComparisonResult,
    ConversationRecord,
    DraftLetterRequest,
    DraftLetterResponse,
    ProcessedDocument,
)
from ai_engine.processing.extractor import DocumentProcessor
from ai_engine.rag.pipeline import RAGPipeline
from ai_engine.security.pii import IDENTITY_DOCUMENT_TYPES


class AIEngineService:
    """Facade coordinating DocumentProcessor, RAGPipeline, and Document Intelligence."""

    def __init__(
        self,
        config: Optional[AIEngineConfig] = None,
        processor: Optional[DocumentProcessor] = None,
        rag_pipeline: Optional[RAGPipeline] = None,
    ) -> None:
        self.config = config or get_config()
        self.processor = processor or DocumentProcessor(self.config)
        self.rag = rag_pipeline or RAGPipeline(self.config)
        self._documents: Dict[str, ProcessedDocument] = {}

    def process_and_index_document(
        self,
        file_path: str,
        document_id: Optional[str] = None,
        declared_type: Optional[str] = None,
        scheme_id: Optional[str] = None,
        user_consent: bool = False,
    ) -> ProcessedDocument:
        """Process a PDF/image file, validate consent, and index its chunks into RAG."""
        processed = self.processor.process_file(
            file_path=file_path,
            document_id=document_id,
            declared_type=declared_type,
            user_consent=user_consent,
        )
        self._documents[processed.metadata.document_id] = processed
        self.rag.ingest_document(processed, scheme_id=scheme_id)
        return processed

    def analyze_document(
        self, request: AnalyzeDocumentRequest
    ) -> AnalyzeDocumentResponse:
        """Analyze an already-indexed document or process a filePath on demand."""
        doc = self._documents.get(request.documentId)
        if doc is None:
            if not request.filePath:
                raise KeyError(f"Document '{request.documentId}' is not indexed and no filePath was provided.")
            doc = self.process_and_index_document(
                file_path=request.filePath,
                document_id=request.documentId,
                user_consent=request.userConsent,
            )

        intelligence = extract_notification_intelligence(doc)
        extracted_fields: Dict[str, Any] = {
            "documentType": doc.metadata.document_type.value,
            "detectedLanguage": doc.metadata.detected_language.value,
            "pageCount": doc.metadata.page_count,
            "notificationNumber": doc.metadata.notification_number,
            "issuedDate": doc.metadata.issued_date,
            "effectiveDate": doc.metadata.effective_date,
            "eligibilityCount": len(intelligence.eligibility_conditions),
            "requiredDocuments": intelligence.required_documents,
            "deadlines": [d.model_dump() for d in intelligence.deadlines],
            "monetaryLimits": [m.model_dump() for m in intelligence.monetary_limits],
            "formFields": [f.model_dump() for f in intelligence.form_fields],
        }

        if doc.metadata.document_type.value in IDENTITY_DOCUMENT_TYPES:
            support_info = extract_supporting_document_info(
                doc, user_consent=request.userConsent
            )
            extracted_fields["supportingDocument"] = support_info.extracted_fields

        return AnalyzeDocumentResponse(
            summary=intelligence.summary,
            citizenSummary=intelligence.citizen_friendly_summary,
            extractedFields=extracted_fields,
            intelligence=intelligence,
            warnings=intelligence.warnings,
        )

    def chat_with_documents(self, request: ChatRequest) -> ChatResponse:
        """Run grounded multilingual Q&A with citations."""
        return self.rag.answer_question(request)

    def get_chat_history(self) -> List[ConversationRecord]:
        """Return stored conversation histories."""
        return self.rag.get_history()

    def compare_documents_by_id(self, document_ids: List[str]) -> ComparisonResult:
        """Compare two or more indexed documents and detect contradictions."""
        docs: List[ProcessedDocument] = []
        for did in document_ids:
            doc = self._documents.get(did)
            if doc is None:
                raise KeyError(f"Document '{did}' not found in AI engine index.")
            docs.append(doc)
        return compare_documents(docs)

    def draft_application_letter(
        self, request: DraftLetterRequest
    ) -> DraftLetterResponse:
        """Generate a draft application letter in EN/HI/TE."""
        intel = None
        if request.documentId and request.documentId in self._documents:
            intel = extract_notification_intelligence(self._documents[request.documentId])
        return generate_draft_application_letter(request, intelligence=intel)
