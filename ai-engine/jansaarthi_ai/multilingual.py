"""Multilingual NLP support for English (en), Hindi (hi), and Telugu (te).

Handles:
- Unicode script language detection
- Cross-lingual query expansion to retrieve English scheme records from Hindi/Telugu queries
- Official terminology, financial amount, and date preservation
- Grounded response translation / localization framing
"""

from __future__ import annotations

import re

from jansaarthi_ai.llm import LLMRouter
from jansaarthi_ai.schemas import LanguageCode

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_TELUGU_RE = re.compile(r"[\u0C00-\u0C7F]")
_LATIN_RE = re.compile(r"[A-Za-z]")

# High-value cross-lingual government welfare glossary (HI / TE -> EN retrieval terms).
_CROSS_LINGUAL_GLOSSARY: dict[str, str] = {
    # Hindi
    "आय": "income",
    "वार्षिक आय": "annual family income",
    "परिवार": "family",
    "पात्रता": "eligibility",
    "छात्रवृत्ति": "scholarship",
    "किसान": "farmer agriculture",
    "पेंशन": "pension",
    "विकलांगता": "disability",
    "लाभ": "benefit amount",
    "दस्तावेज": "required documents",
    "दस्तावेज़": "required documents",
    "आवेदन": "application procedure",
    "अंतिम तिथि": "deadline closing date",
    "तिथि": "date",
    "उम्र": "age limit",
    "आयु": "age limit",
    "भूमि": "land ownership",
    "राशन कार्ड": "ration card",
    "आंध्र प्रदेश": "Andhra Pradesh",
    "तेलंगाना": "Telangana",
    "स्नातक": "undergraduate",
    "शिक्षा": "education",
    # Telugu
    "ఆదాయం": "income",
    "వార్షిక ఆదాయం": "annual family income",
    "కుటుంబం": "family",
    "అర్హత": "eligibility",
    "ఉపకారవేతనం": "scholarship",
    "స్కాలర్‌షిప్": "scholarship",
    "రైతు": "farmer agriculture",
    "రైతులు": "farmer agriculture",
    "పెన్షన్": "pension",
    "వైకల్యం": "disability",
    "ప్రయోజనం": "benefit amount",
    "పత్రాలు": "required documents",
    "దరఖాస్తు": "application procedure",
    "చివరి తేదీ": "deadline closing date",
    "తేదీ": "date",
    "వయస్సు": "age limit",
    "భూమి": "land ownership",
    "రేషన్ కార్డు": "ration card",
    "ఆంధ్ర ప్రదేశ్": "Andhra Pradesh",
    "ఆంధ్రప్రదేశ్": "Andhra Pradesh",
    "తెలంగాణ": "Telangana",
    "డిగ్రీ": "undergraduate",
    "విద్య": "education",
}

LANGUAGE_LABELS: dict[LanguageCode, str] = {
    LanguageCode.EN: "English",
    LanguageCode.HI: "Hindi (हिन्दी)",
    LanguageCode.TE: "Telugu (తెలుగు)",
}

SPEECH_LOCALES: dict[LanguageCode, str] = {
    LanguageCode.EN: "en-IN",
    LanguageCode.HI: "hi-IN",
    LanguageCode.TE: "te-IN",
}

REFUSAL_MESSAGES: dict[LanguageCode, str] = {
    LanguageCode.EN: (
        "Insufficient official evidence was found in the indexed documents to answer this question reliably. "
        "Please verify directly on the official government portal or upload the relevant circular."
    ),
    LanguageCode.HI: (
        "इस प्रश्न का विश्वसनीय उत्तर देने के लिए अनुक्रमित दस्तावेज़ों में पर्याप्त आधिकारिक प्रमाण नहीं मिले। "
        "कृपया आधिकारिक सरकारी पोर्टल पर सीधे सत्यापित करें या संबंधित अधिसूचना अपलोड करें।"
    ),
    LanguageCode.TE: (
        "ఈ ప్రశ్నకు నమ్మకమైన సమాధానం ఇవ్వడానికి సూచిక చేసిన పత్రాలలో తగిన అధికారిక ఆధారాలు లభించలేదు. "
        "దయచేసి అధికారిక ప్రభుత్వ పోర్టల్‌లో నేరుగా ధృవీకరించండి లేదా సంబంధిత నోటిఫికేషన్‌ను అప్‌లోడ్ చేయండి."
    ),
}

OFFICIAL_SECTION_HEADERS: dict[LanguageCode, str] = {
    LanguageCode.EN: "Official Document Statements:",
    LanguageCode.HI: "आधिकारिक दस्तावेज़ कथन:",
    LanguageCode.TE: "అధికారిక పత్ర ప్రకటనలు:",
}


def detect_language(text: str) -> LanguageCode:
    """Detect English, Hindi, or Telugu using Unicode script counts."""
    if not text or not text.strip():
        return LanguageCode.EN
    te_count = len(_TELUGU_RE.findall(text))
    hi_count = len(_DEVANAGARI_RE.findall(text))
    en_count = len(_LATIN_RE.findall(text))

    if te_count > 0 and te_count >= hi_count and te_count >= (en_count * 0.25):
        return LanguageCode.TE
    if hi_count > 0 and hi_count > te_count and hi_count >= (en_count * 0.25):
        return LanguageCode.HI
    return LanguageCode.EN


def expand_query_to_english(query: str, detected_lang: LanguageCode) -> str:
    """Expand Hindi/Telugu queries with deterministic English welfare glossary terms."""
    if detected_lang == LanguageCode.EN:
        return query
    additions: list[str] = []
    lowered = query.lower()
    # Sort longer phrases first for exact phrase matching.
    for phrase in sorted(_CROSS_LINGUAL_GLOSSARY.keys(), key=len, reverse=True):
        if phrase in lowered:
            en_term = _CROSS_LINGUAL_GLOSSARY[phrase]
            if en_term not in additions:
                additions.append(en_term)
    if not additions:
        return query
    return f"{query} {' '.join(additions)}"


def translate_query_grounded(
    query: str,
    target_lang: LanguageCode,
    llm: LLMRouter | None = None,
) -> str:
    """Translate a query toward `target_lang` preserving official terms, numbers, and dates."""
    detected = detect_language(query)
    if detected == target_lang:
        return query

    if llm is not None and (llm.config.has_gemini_chat or llm.config.has_groq):
        res = llm.generate(
            system_prompt=(
                "You translate citizen welfare queries accurately while preserving official scheme names, "
                "monetary amounts, dates, and legal terms verbatim. Output only the translated query."
            ),
            user_prompt=f"Translate to {LANGUAGE_LABELS[target_lang]}: {query}",
            temperature=0.0,
            offline_fallback_text=expand_query_to_english(query, detected)
            if target_lang == LanguageCode.EN
            else query,
        )
        return res.text or query

    return expand_query_to_english(query, detected) if target_lang == LanguageCode.EN else query


def localized_refusal(language: LanguageCode) -> str:
    return REFUSAL_MESSAGES.get(language, REFUSAL_MESSAGES[LanguageCode.EN])
