"""Text cleaning and normalization for Indian government documents."""

from __future__ import annotations

import re
import unicodedata


_MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")
_HYPHEN_BREAK_RE = re.compile(r"([A-Za-z])-\n([A-Za-z])")
_PAGE_NUMBER_LINE_RE = re.compile(
    r"(?im)^\s*(?:page\s*\d+(?:\s*of\s*\d+)?|\-\s*\d+\s*\-)\s*$"
)


def clean_text(raw_text: str) -> str:
    """Normalize Unicode, fix line-break hyphenation, and strip OCR/PDF noise."""
    if not raw_text:
        return ""

    # Preserve Devanagari and Telugu combining marks cleanly
    text = unicodedata.normalize("NFC", raw_text)
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    text = _HYPHEN_BREAK_RE.sub(r"\1\2", text)

    cleaned_lines = []
    for line in text.split("\n"):
        if _PAGE_NUMBER_LINE_RE.match(line):
            continue
        stripped = _MULTI_SPACE_RE.sub(" ", line).strip()
        cleaned_lines.append(stripped)

    joined = "\n".join(cleaned_lines)
    joined = _MULTI_NEWLINE_RE.sub("\n\n", joined)
    return joined.strip()
