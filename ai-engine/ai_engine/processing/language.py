"""Multilingual language detection for English, Hindi, and Telugu."""

from __future__ import annotations

from ai_engine.models.schemas import LanguageCode


def detect_language(text: str) -> LanguageCode:
    """Detect whether text is primarily English (en), Hindi (hi), or Telugu (te).

    Uses Unicode block counts for Devanagari (U+0900..U+097F) and Telugu
    (U+0C00..U+0C7F) so detection works deterministically offline even on
    short queries or mixed-script Indian government documents.
    """
    if not text or not text.strip():
        return LanguageCode.EN

    devanagari = 0
    telugu = 0
    latin = 0

    for ch in text:
        code = ord(ch)
        if 0x0900 <= code <= 0x097F:
            devanagari += 1
        elif 0x0C00 <= code <= 0x0C7F:
            telugu += 1
        elif ("A" <= ch <= "Z") or ("a" <= ch <= "z"):
            latin += 1

    # Even in mixed-script documents (e.g. English scheme codes + Telugu/Hindi body),
    # prefer the regional script if it has meaningful presence.
    if telugu >= 3 and telugu >= devanagari and telugu >= latin * 0.2:
        return LanguageCode.TE
    if devanagari >= 3 and devanagari >= telugu and devanagari >= latin * 0.2:
        return LanguageCode.HI
    return LanguageCode.EN
