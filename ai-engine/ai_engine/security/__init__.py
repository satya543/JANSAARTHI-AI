"""Security, PII redaction, consent enforcement, and prompt-injection guards."""

from ai_engine.security.pii import (
    IDENTITY_DOCUMENT_TYPES,
    OCR_AUTHENTICITY_DISCLAIMER,
    ensure_identity_consent,
    redact_pii,
    sanitize_untrusted_text,
    wrap_untrusted_document,
)

__all__ = [
    "IDENTITY_DOCUMENT_TYPES",
    "OCR_AUTHENTICITY_DISCLAIMER",
    "ensure_identity_consent",
    "redact_pii",
    "sanitize_untrusted_text",
    "wrap_untrusted_document",
]
