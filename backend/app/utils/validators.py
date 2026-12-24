"""Validation helpers for UUID identifiers and emails."""

from __future__ import annotations

import re
from uuid import UUID

from app.core.exceptions import BadRequestError

_UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)


def is_valid_uuid(value: object) -> bool:
    return isinstance(value, str) and bool(_UUID_RE.match(value))


def parse_uuid(value: object, field_name: str = "id") -> str:
    """Validate and canonicalize a PostgreSQL/Supabase UUID string."""
    if isinstance(value, UUID):
        return str(value)
    if not is_valid_uuid(value):
        raise BadRequestError(f"Invalid {field_name}", "invalid_id")
    return str(value).lower()


def normalize_email(email: str) -> str:
    return email.strip().lower()
