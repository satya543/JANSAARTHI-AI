"""JSON-safe serialization for Supabase/PostgreSQL records."""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any
from uuid import UUID

from app.utils.time import utcnow


def serialize_record(value: Any) -> Any:
    """Recursively convert UUIDs, datetimes and Decimals to JSON-friendly types."""
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, (date, Decimal)):
        return str(value)
    if isinstance(value, dict):
        result: dict[str, Any] = {}
        for key, item in value.items():
            result["id" if key == "_id" else key] = serialize_record(item)
        return result
    if isinstance(value, (list, tuple)):
        return [serialize_record(item) for item in value]
    return value


def public_user(user: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of a user row without sensitive fields."""
    return {key: value for key, value in user.items() if key != "password_hash"}


def stamp_times(document: dict[str, Any], *, update: bool = False) -> dict[str, Any]:
    """Add created_at/updated_at timestamps to a new record."""
    now = utcnow()
    if "created_at" not in document:
        document["created_at"] = now
    if update:
        document["updated_at"] = now
    else:
        document.setdefault("updated_at", now)
    return document
