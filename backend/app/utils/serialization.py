"""Convert MongoDB documents into JSON-friendly dictionaries."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId

from app.utils.time import utcnow


def serialize_mongo(value: Any) -> Any:
    """Recursively convert ObjectIds/datetimes and rename ``_id`` to ``id``."""
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, dict):
        result: dict[str, Any] = {}
        for key, item in value.items():
            if key == "_id":
                result["id"] = serialize_mongo(item)
            else:
                result[key] = serialize_mongo(item)
        return result
    if isinstance(value, (list, tuple)):
        return [serialize_mongo(item) for item in value]
    return value


def public_user(user: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of a user document without sensitive fields."""
    return {key: value for key, value in user.items() if key not in {"password_hash"}}


def stamp_times(document: dict[str, Any], *, update: bool = False) -> dict[str, Any]:
    """Add created_at/updated_at timestamps to a new document."""
    now = utcnow()
    if "created_at" not in document:
        document["created_at"] = now
    if update:
        document["updated_at"] = now
    else:
        document.setdefault("updated_at", now)
    return document
