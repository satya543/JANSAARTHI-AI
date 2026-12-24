"""JANSAARTHI-AI complete intelligence layer package."""

from jansaarthi_ai.config import AIConfig, get_ai_config
from jansaarthi_ai.consistency import DocumentConsistencyAssistant
from jansaarthi_ai.contradiction import ContradictionDetector
from jansaarthi_ai.document_intelligence import extract_document_intelligence
from jansaarthi_ai.eligibility_intelligence import EligibilityIntelligence
from jansaarthi_ai.embeddings import GeminiEmbeddingService
from jansaarthi_ai.form_copilot import SmartFormCopilot
from jansaarthi_ai.ingestion import DocumentIngestionPipeline, UnsupportedDocumentError
from jansaarthi_ai.llm import LLMRouter
from jansaarthi_ai.multilingual import detect_language, expand_query_to_english
from jansaarthi_ai.rag import RAGPipeline
from jansaarthi_ai.scheme_comparison import SchemeComparisonIntelligence
from jansaarthi_ai.service import JanSaarthiAIService
from jansaarthi_ai.vector_store import (
    InMemoryPgVectorMirror,
    SupabasePgVectorStore,
    build_vector_store,
)
from jansaarthi_ai.voice import VoiceAssistant

__all__ = [
    "AIConfig",
    "ContradictionDetector",
    "DocumentConsistencyAssistant",
    "DocumentIngestionPipeline",
    "EligibilityIntelligence",
    "GeminiEmbeddingService",
    "InMemoryPgVectorMirror",
    "JanSaarthiAIService",
    "LLMRouter",
    "RAGPipeline",
    "SchemeComparisonIntelligence",
    "SmartFormCopilot",
    "SupabasePgVectorStore",
    "UnsupportedDocumentError",
    "VoiceAssistant",
    "build_vector_store",
    "detect_language",
    "expand_query_to_english",
    "extract_document_intelligence",
    "get_ai_config",
]
