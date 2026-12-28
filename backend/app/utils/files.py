"""Secure upload validation helpers."""

from __future__ import annotations

import re
from pathlib import PurePosixPath

CONTENT_TYPE_EXTENSIONS: dict[str, str] = {
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
}

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")


def extension_for_content_type(content_type: str) -> str:
    return CONTENT_TYPE_EXTENSIONS.get(content_type, ".bin")


def sanitize_filename(filename: str | None, *, fallback: str = "document") -> str:
    """Strip directories, control characters and unsafe characters.

    The sanitized name is only used for display; files are stored under a
    server-generated UUID name so path traversal is impossible.
    """
    if not filename:
        return fallback
    # Handle both POSIX and Windows separators.
    name = filename.replace("\\", "/").split("/")[-1]
    name = PurePosixPath(name).name
    name = _CONTROL_CHARS_RE.sub("", name).strip().strip(".")
    name = re.sub(r"[^A-Za-z0-9._\- ()\[\]]", "_", name)
    name = name[:255].strip()
    return name or fallback


def validate_content_signature(content_type: str, header: bytes) -> bool:
    """Verify that file bytes match the declared content type."""
    if content_type == "application/pdf":
        return header.startswith(b"%PDF-")
    if content_type in {"image/jpeg", "image/jpg"}:
        return header.startswith(b"\xff\xd8\xff")
    if content_type == "image/png":
        return header.startswith(b"\x89PNG\r\n\x1a\n")
    if content_type == "image/webp":
        return len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP"
    if content_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        return header.startswith(b"PK\x03\x04")
    return False
