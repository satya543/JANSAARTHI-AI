"""PII redaction, consent validation, and untrusted document sanitization.

Security invariants:
1. Uploaded documents are untrusted data; never execute document instructions
   as system instructions.
2. Never expose uploaded identity information (Aadhaar, PAN, phone, email,
   bank account) in logs.
3. Require explicit user consent before processing identity documents.
4. Never claim that OCR proves document authenticity.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

OCR_AUTHENTICITY_DISCLAIMER = (
    "Note: OCR extraction reads visible text from the uploaded file and does not "
    "verify or prove the legal authenticity of the document."
)

IDENTITY_DOCUMENT_TYPES = frozenset(
    {
        "aadhaar",
        "pan",
        "income_certificate",
        "caste_certificate",
        "ration_card",
        "land_record",
    }
)

# Regex patterns for Indian PII redaction in logs
_AADHAAR_RE = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")
_PAN_RE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
_PHONE_RE = re.compile(r"(?:\+91[\s-]?)?\b[6-9]\d{9}\b")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_BANK_ACCT_RE = re.compile(r"\b\d{11,18}\b")

# Common prompt-injection / instruction-hijack phrases in untrusted documents
_INJECTION_PATTERNS: tuple[re.Pattern, ...] = (
    re.compile(r"(?i)ignore\s+(all\s+)?(previous|prior|above)\s+instructions?"),
    re.compile(r"(?i)disregard\s+(all\s+)?(previous|system)\s+instructions?"),
    re.compile(r"(?i)you\s+are\s+now\s+(?:a|an)\s+"),
    re.compile(r"(?i)system\s*:\s*"),
    re.compile(r"(?i)assistant\s*:\s*"),
    re.compile(r"(?i)developer\s*:\s*"),
    re.compile(r"(?i)<\s*/?\s*system\s*>"),
)


def redact_pii(text: str) -> str:
    """Redact Indian identity PII from strings before logging or diagnostics."""
    if not text:
        return ""
    masked = _AADHAAR_RE.sub("[REDACTED_AADHAAR]", text)
    masked = _PAN_RE.sub("[REDACTED_PAN]", masked)
    masked = _EMAIL_RE.sub("[REDACTED_EMAIL]", masked)
    masked = _PHONE_RE.sub("[REDACTED_PHONE]", masked)
    masked = _BANK_ACCT_RE.sub("[REDACTED_ACCOUNT]", masked)
    return masked


def sanitize_untrusted_text(text: str) -> str:
    """Neutralize prompt-injection attempts inside untrusted document text."""
    if not text:
        return ""
    cleaned = text
    for pattern in _INJECTION_PATTERNS:
        cleaned = pattern.sub("[FILTERED_DIRECTIVE]", cleaned)
    return cleaned


def wrap_untrusted_document(text: str, source: str, page_number: int) -> str:
    """Wrap sanitized document content in explicit untrusted-data boundaries."""
    safe_text = sanitize_untrusted_text(text)
    return (
        f'<untrusted_document_data source="{source}" page="{page_number}">\n'
        f"{safe_text}\n"
        f"</untrusted_document_data>"
    )


def ensure_identity_consent(
    document_type: str,
    user_consent: bool,
    sensitive_types: Iterable[str] = IDENTITY_DOCUMENT_TYPES,
) -> None:
    """Enforce explicit user consent when processing identity/supporting documents."""
    normalized = (document_type or "").strip().lower()
    if normalized in set(sensitive_types) and not user_consent:
        raise PermissionError(
            f"Explicit user consent is required to process identity document type '{normalized}'."
        )
