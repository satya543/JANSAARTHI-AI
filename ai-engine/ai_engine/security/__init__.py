"""Security, PII redaction, consent enforcement, and prompt-injection guards."""

from ai_engine.security.pii import (
    OCR_AUTHENTICITY_DISCLAIMER,
    IDENTITY_DOCUMENT_TYPES,
    ensure_identity_consent,
    redact_pii,
    sanitize_untrusted_text,
    wrap_untrusted_document,
)

__all__ = [
    "OCR_AUTHENTICITY_DISCLAIMER",
    "IDENTITY_DOCUMENT_TYPES",
    "ensure_identity_consent",
    "redact_pii",
    "sanitize_untrusted_text",
    "wrap_untrusted_document",
]
