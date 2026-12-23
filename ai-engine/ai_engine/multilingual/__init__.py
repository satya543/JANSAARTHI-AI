"""Phase 5: Multilingual AI support for English, Hindi, and Telugu."""

from ai_engine.multilingual.translator import (
    CONCEPT_GLOSSARY,
    expand_query_multilingual,
    format_grounded_response,
    get_localized_message,
)

__all__ = [
    "CONCEPT_GLOSSARY",
    "expand_query_multilingual",
    "format_grounded_response",
    "get_localized_message",
]
