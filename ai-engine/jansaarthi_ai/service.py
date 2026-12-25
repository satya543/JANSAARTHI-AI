"""Unified orchestration facade for the JANSAARTHI-AI intelligence layer."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

from backend.eligibility.models import (
    ApplicationReadinessResult,
    SchemeComparisonResult,
    SchemeDefinition,
    SupportingDocument,
    UserProfile,
)
from backend.eligibility.readiness import ApplicationReadinessEngine
from backend.eligibility.schemes_catalog import REFERENCE_SCHEMES
from backend.monitoring.metrics import (
    DEFAULT_METRICS,
    JanSaarthiMetrics,
    track_ai_processing,
)
from jansaarthi_ai.config import AIConfig, get_ai_config
from jansaarthi_ai.consistency import DocumentConsistencyAssistant
from jansaarthi_ai.contradiction import ContradictionDetector
from jansaarthi_ai.document_intelligence import extract_document_intelligence
from jansaarthi_ai.eligibility_intelligence import (
    EligibilityIntelligence,
    EligibilitySimulationResponse,
)
from jansaarthi_ai.embeddings import GeminiEmbeddingService
from jansaarthi_ai.form_copilot import SmartFormCopilot
from jansaarthi_ai.ingestion import DocumentIngestionPipeline
from jansaarthi_ai.llm import LLMRouter
from jansaarthi_ai.rag import RAGPipeline
from jansaarthi_ai.schemas import (
    ContradictionReport,
    CopilotDraftResponse,
    DocumentConsistencyReport,
    DocumentIntelligenceReport,
    ExplanationMode,
    LanguageCode,
    ProcessedDocument,
    RAGQueryRequest,
    RAGQueryResponse,
    VoiceQueryRequest,
    VoiceQueryResponse,
)
from jansaarthi_ai.scheme_comparison import SchemeComparisonIntelligence
from jansaarthi_ai.vector_store import VectorStoreProtocol, build_vector_store
from jansaarthi_ai.voice import VoiceAssistant


class JanSaarthiAIService:
    """Single facade coordinating RAG, Gemini/Groq, pgvector, intelligence, eligibility, and voice."""

    def __init__(
        self,
        config: AIConfig | None = None,
        embedding_service: GeminiEmbeddingService | None = None,
        vector_store: VectorStoreProtocol | None = None,
        llm_router: LLMRouter | None = None,
        ingestion: DocumentIngestionPipeline | None = None,
        metrics: JanSaarthiMetrics | None = None,
    ) -> None:
        self.config = config or get_ai_config()
        self.metrics = metrics or DEFAULT_METRICS
        self.embeddings = embedding_service or GeminiEmbeddingService(config=self.config)
        self.vector_store = vector_store or build_vector_store(config=self.config)
        self.llm = llm_router or LLMRouter(config=self.config)
        self.ingestion = ingestion or DocumentIngestionPipeline(config=self.config)
        self.rag = RAGPipeline(
            config=self.config,
            embedding_service=self.embeddings,
            vector_store=self.vector_store,
            llm_router=self.llm,
        )
        self.contradiction_detector = ContradictionDetector()
        self.eligibility_intel = EligibilityIntelligence(llm_router=self.llm)
        self.readiness_engine = ApplicationReadinessEngine()
        self.copilot = SmartFormCopilot()
        self.consistency = DocumentConsistencyAssistant()
        self.comparison = SchemeComparisonIntelligence(vector_store=self.vector_store)
        self.voice = VoiceAssistant(rag_pipeline=self.rag, config=self.config)
        self._documents: dict[str, ProcessedDocument] = {}

    def ingest_and_index_file(
        self,
        file_path: str | Path,
        document_id: str | None = None,
        declared_type: str | None = None,
        scheme_id: str | None = None,
        version: str | None = None,
        source_url: str | None = None,
        user_consent: bool = False,
    ) -> tuple[ProcessedDocument, int]:
        try:
            with track_ai_processing("document_ingestion", pipeline="pymupdf_ocr_gemini", metrics=self.metrics):
                processed = self.ingestion.ingest_file(
                    file_path=file_path,
                    document_id=document_id,
                    declared_type=declared_type,
                    scheme_id=scheme_id,
                    version=version,
                    source_url=source_url,
                    user_consent=user_consent,
                )
                indexed_count = self.rag.index_document(processed)
            self._documents[processed.metadata.document_id] = processed
            return processed, indexed_count
        except Exception as exc:
            self.metrics.record_document_failure(
                document_type=declared_type or "unknown",
                reason=type(exc).__name__,
            )
            raise

    def ingest_and_index_text(self, **kwargs: Any) -> tuple[ProcessedDocument, int]:
        processed = self.ingestion.ingest_text(**kwargs)
        indexed_count = self.rag.index_document(processed)
        self._documents[processed.metadata.document_id] = processed
        return processed, indexed_count

    def index_reference_schemes(self, schemes: dict[str, SchemeDefinition] | None = None) -> int:
        catalog = schemes or REFERENCE_SCHEMES
        total = 0
        for scheme in catalog.values():
            summary_text = (
                f"{scheme.name} ({scheme.short_name or ''}). "
                f"Ministry: {scheme.ministry_or_department}. Category: {scheme.category}. "
                f"{scheme.summary} States: {', '.join(scheme.applicable_states or ['ALL'])}. "
                f"Income limit: {scheme.income_limit_inr or scheme.income_limit_note or 'See official rules'}. "
                f"Age: {scheme.min_age or 'any'} to {scheme.max_age or 'any'}."
            )
            total += self.rag.index_scheme(
                scheme_id=scheme.scheme_id,
                scheme_text=summary_text,
                metadata={"title": scheme.name, "source_url": scheme.official_portal_url},
            )
        return total

    def analyze_document(self, document_id: str) -> DocumentIntelligenceReport:
        doc = self._documents.get(document_id)
        if doc is None:
            raise KeyError(f"Document '{document_id}' not found in AI index.")
        return extract_document_intelligence(doc)

    def ask(self, request: RAGQueryRequest) -> RAGQueryResponse:
        with track_ai_processing("rag_query", pipeline=request.provider, metrics=self.metrics):
            return self.rag.answer_question(request)

    def ask_voice(self, request: VoiceQueryRequest) -> VoiceQueryResponse:
        with track_ai_processing("voice_query", pipeline=self.config.voice_provider, metrics=self.metrics):
            return self.voice.handle_voice_query(request)

    def detect_contradictions(self, document_ids: list[str]) -> ContradictionReport:
        docs: list[ProcessedDocument] = []
        for did in document_ids:
            doc = self._documents.get(did)
            if doc is None:
                raise KeyError(f"Document '{did}' not found in AI index.")
            docs.append(doc)
        return self.contradiction_detector.compare_documents(docs)

    def simulate_eligibility(
        self,
        profile: UserProfile,
        scheme_id: str,
        documents: list[SupportingDocument] | None = None,
        language: LanguageCode = LanguageCode.EN,
        explanation_mode: ExplanationMode = ExplanationMode.SIMPLE,
        reference_date: date | None = None,
    ) -> EligibilitySimulationResponse:
        catalog = self.comparison.load_available_schemes()
        scheme = catalog.get(scheme_id)
        if scheme is None:
            raise KeyError(f"Scheme '{scheme_id}' not found.")
        res = self.eligibility_intel.simulate(
            profile=profile,
            scheme=scheme,
            documents=documents,
            language=language,
            explanation_mode=explanation_mode,
            reference_date=reference_date,
        )
        self.metrics.record_eligibility_assessment(
            scheme_id=scheme.scheme_id,
            status=res.assessment.status.value,
        )
        return res

    def copilot_form_draft(
        self,
        scheme_id: str,
        profile: UserProfile,
        documents: list[SupportingDocument] | None = None,
        approved_fields: set[str] | None = None,
        draft_overrides: dict[str, Any] | None = None,
        reference_date: date | None = None,
    ) -> CopilotDraftResponse:
        catalog = self.comparison.load_available_schemes()
        scheme = catalog.get(scheme_id)
        if scheme is None:
            raise KeyError(f"Scheme '{scheme_id}' not found.")
        return self.copilot.build_draft_guidance(
            scheme=scheme,
            profile=profile,
            documents=documents,
            approved_fields=approved_fields,
            draft_overrides=draft_overrides,
            reference_date=reference_date,
        )

    def check_document_consistency(
        self,
        profile: UserProfile,
        documents: list[SupportingDocument],
        expected_fields: list[str] | None = None,
        reference_date: date | None = None,
    ) -> DocumentConsistencyReport:
        return self.consistency.analyze(
            profile=profile,
            documents=documents,
            expected_fields=expected_fields,
            reference_date=reference_date,
        )

    def compare_schemes(
        self,
        scheme_ids: list[str],
        user_profile: UserProfile | None = None,
        reference_date: date | None = None,
    ) -> SchemeComparisonResult:
        return self.comparison.compare(
            scheme_ids=scheme_ids,
            user_profile=user_profile,
            reference_date=reference_date,
        )

    def calculate_readiness(
        self,
        scheme_id: str,
        profile: UserProfile,
        documents: list[SupportingDocument] | None = None,
        reference_date: date | None = None,
    ) -> ApplicationReadinessResult:
        catalog = self.comparison.load_available_schemes()
        scheme = catalog.get(scheme_id)
        if scheme is None:
            raise KeyError(f"Scheme '{scheme_id}' not found.")
        return self.readiness_engine.calculate(
            scheme=scheme,
            profile=profile,
            documents=documents,
            reference_date=reference_date,
        )
