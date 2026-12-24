"""PII-safe security helpers.

JWT verification is delegated to Supabase Auth (see
``app.integrations.supabase.auth.SupabaseAuthAdapter``). This module contains
only redaction and safe-logging utilities used across the backend.
"""

from __future__ import annotations

import re

_AADHAAR_RE = re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b")
_PAN_RE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
_EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
_PHONE_RE = re.compile(r"\b(?:\+91[\s-]?)?[6-9]\d{9}\b")
_BEARER_RE = re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._\-]+")
_SECRET_RE = re.compile(r"(?i)((?:token|secret|password|api[_-]?key)\s*[:=]\s*)[^\s,;]+")


def redact_pii(text: str) -> str:
    """Mask citizen identifiers and credentials before writing logs."""
    redacted = _BEARER_RE.sub(r"\1[REDACTED]", text)
    redacted = _SECRET_RE.sub(r"\1[REDACTED]", redacted)
    redacted = _AADHAAR_RE.sub("[REDACTED_AADHAAR]", redacted)
    redacted = _PAN_RE.sub("[REDACTED_PAN]", redacted)
    redacted = _EMAIL_RE.sub("[REDACTED_EMAIL]", redacted)
    redacted = _PHONE_RE.sub("[REDACTED_PHONE]", redacted)
    return redacted
