"""Phase 4 & 6: Document Intelligence, Comparison, Contradiction Detection, and Draft Letters."""

from ai_engine.intelligence.comparator import compare_documents
from ai_engine.intelligence.draft_letter import generate_draft_application_letter
from ai_engine.intelligence.extractor_intelligence import (
    extract_notification_intelligence,
    extract_supporting_document_info,
)

__all__ = [
    "compare_documents",
    "extract_notification_intelligence",
    "extract_supporting_document_info",
    "generate_draft_application_letter",
]
