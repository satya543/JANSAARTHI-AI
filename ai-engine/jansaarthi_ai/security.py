"""Security, PII minimization, consent verification, and prompt-injection defense."""

from __future__ import annotations

import re

IDENTITY_DOCUMENT_TYPES: frozenset[str] = frozenset(
    {
        "aadhaar",
        "aadhaar_card",
        "pan",
        "pan_card",
        "voter_id",
        "passport",
        "driving_license",
        "bank_passbook",
    }
)

_AADHAAR_RE = re.compile(r"\b(\d{4})[\s\-]?(\d{4})[\s\-]?(\d{4})\b")
_PAN_RE = re.compile(r"\b([A-Z]{5})([0-9]{4})([A-Z])\b")
_MOBILE_RE = re.compile(r"\b(?:\+91[\s\-]?)?([6-9]\d{2})\d{4}(\d{3})\b")
_EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+\-])[A-Za-z0-9._%+\-]*@([A-Za-z0-9.\-]+\.[A-Za-z]{2,})\b")

_PROMPT_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"ignore\s+(?:(?:all|previous|above|prior)\s+)+(?:instructions|prompts|rules)",
        re.IGNORECASE,
    ),
    re.compile(r"disregard\s+(the\s+)?(system|previous)\s+(prompt|instructions)", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(a|an)\s+", re.IGNORECASE),
    re.compile(r"override\s+(system|safety|eligibility)\s+(prompt|rules|instructions)", re.IGNORECASE),
    re.compile(r"reveal\s+(your\s+)?(system\s+prompt|api\s*key|secret)", re.IGNORECASE),
    re.compile(r"act\s+as\s+admin|bypass\s+(verification|rules)", re.IGNORECASE),
)


def redact_pii(text: str) -> str:
    """Redact Aadhaar, PAN, phone numbers, and emails before logging or returning diagnostics."""
    if not text:
        return ""
    masked = _AADHAAR_RE.sub(r"XXXX-XXXX-\3", text)
    masked = _PAN_RE.sub(r"XXXXX\2\3", masked)
    masked = _MOBILE_RE.sub(r"\1XXXX\2", masked)
    masked = _EMAIL_RE.sub(r"\1***@\2", masked)
    return masked


def mask_identifier_value(field_name: str, value: str | None) -> str:
    """Mask sensitive identifier values for consistency reports and copilot previews."""
    if not value:
        return ""
    raw = str(value).strip()
    lower = field_name.lower()
    if any(k in lower for k in ("aadhaar", "account", "pan", "id_number", "voter", "passport")):
        if len(raw) <= 4:
            return "X" * len(raw)
        return f"{'X' * (len(raw) - 4)}{raw[-4:]}"
    return redact_pii(raw)


def sanitize_untrusted_text(text: str) -> tuple[str, bool]:
    """Strip/neutralize prompt-injection directives embedded in uploaded documents.

    Returns `(sanitized_text, injection_detected)`.
    """
    if not text:
        return "", False
    detected = False
    sanitized = text
    for pattern in _PROMPT_INJECTION_PATTERNS:
        if pattern.search(sanitized):
            detected = True
            sanitized = pattern.sub("[REDACTED_UNTRUSTED_DIRECTIVE]", sanitized)
    return sanitized, detected


def wrap_untrusted_context(chunks: list[str]) -> str:
    """Wrap retrieved document snippets in strict XML-style untrusted-data boundaries."""
    sanitized_blocks = []
    for idx, chunk in enumerate(chunks, start=1):
        safe_text, _ = sanitize_untrusted_text(chunk)
        sanitized_blocks.append(f'<untrusted_document_data index="{idx}">\n{safe_text}\n</untrusted_document_data>')
    return "\n\n".join(sanitized_blocks)


def ensure_identity_consent(document_type: str, user_consent: bool) -> None:
    """Require explicit user consent before processing sensitive identity documents."""
    normalized = (document_type or "").strip().lower()
    if normalized in IDENTITY_DOCUMENT_TYPES and not user_consent:
        raise PermissionError(
            f"Explicit user consent is required before processing identity document '{normalized}'."
        )
