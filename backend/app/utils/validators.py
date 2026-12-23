"""Validation helpers for identifiers and ObjectIds."""

from __future__ import annotations

import re

from bson import ObjectId

from app.core.exceptions import BadRequestError

_OBJECT_ID_RE = re.compile(r"^[0-9a-fA-F]{24}$")


def is_valid_object_id(value: object) -> bool:
    return isinstance(value, str) and bool(_OBJECT_ID_RE.match(value))


def parse_object_id(value: str | ObjectId, field_name: str = "id") -> ObjectId:
    """Convert a value into an ObjectId or raise a 400 Bad Request."""
    if isinstance(value, ObjectId):
        return value
    if not isinstance(value, str) or not _OBJECT_ID_RE.match(value):
        raise BadRequestError(f"Invalid {field_name}", "invalid_object_id")
    return ObjectId(value)


def normalize_email(email: str) -> str:
    return email.strip().lower()
