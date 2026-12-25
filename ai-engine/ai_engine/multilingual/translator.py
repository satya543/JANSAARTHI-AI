"""Multilingual query expansion, glossary mapping, and grounded response formatting.

Supports English (en), Hindi (hi), and Telugu (te) while preserving official
scheme names, legal terminology, dates, and financial amounts verbatim.
"""

from __future__ import annotations

import re
from typing import Dict, List, Tuple

from ai_engine.models.schemas import LanguageCode

_TOKEN_RE = re.compile(r"[\w\u0900-\u097F\u0C00-\u0C7F]+", re.UNICODE)

# Cross-lingual concept glossary for Indian government schemes & documents.
# Each entry maps a canonical concept to (en_terms, hi_terms, te_terms).
CONCEPT_GLOSSARY: Dict[str, Tuple[Tuple[str, ...], Tuple[str, ...], Tuple[str, ...]]] = {
    "eligibility": (
        ("eligibility", "eligible", "criteria", "qualification", "who can apply"),
        ("पात्रता", "योग्यता", "कौन आवेदन कर सकता है", "शर्तें"),
        ("అర్హత", "అర్హులు", "ఎవరు దరఖాస్తు చేసుకోవచ్చు", "నిబంధనలు"),
    ),
    "income": (
        ("income", "annual income", "salary", "bpl", "ews", "family income"),
        ("आय", "वार्षिक आय", "परिवार की आय", "गरीबी रेखा"),
        ("ఆదాయం", "వార్షిక ఆదాయం", "కుటుంబ ఆదాయం"),
    ),
    "deadline": (
        ("deadline", "last date", "due date", "closing date", "validity"),
        ("अंतिम तिथि", "आखिरी तारीख", "समय सीमा"),
        ("చివరి తేదీ", "గడువు", "ఆఖరి తేదీ"),
    ),
    "documents": (
        ("documents", "required documents", "certificate", "aadhaar", "pan", "ration card"),
        ("दस्तावेज", "आवश्यक दस्तावेज", "प्रमाण पत्र", "आधार", "पैन"),
        ("పత్రాలు", "అవసరమైన పత్రాలు", "ధృవీకరణ పత్రం", "ఆధార్", "రేషన్ కార్డు"),
    ),
    "benefit": (
        ("benefit", "amount", "assistance", "subsidy", "grant", "rupees", "rs", "inr"),
        ("लाभ", "राशि", "सहायता", "अनुदान", "रुपये"),
        ("ప్రయోజనం", "మొత్తం", "సాయం", "సబ్సిడీ", "రూపాయలు"),
    ),
    "procedure": (
        ("apply", "application", "procedure", "process", "how to apply", "portal", "steps"),
        ("आवेदन", "प्रक्रिया", "कैसे आवेदन करें", "चरण"),
        ("దరఖాస్తు", "విధానం", "ఎలా దరఖాస్తు చేయాలి", "దశలు"),
    ),
    "age": (
        ("age", "minimum age", "maximum age", "years"),
        ("आयु", "उम्र", "न्यूनतम आयु", "अधिकतम आयु"),
        ("వయస్సు", "కనీస వయస్సు", "గరిష్ట వయస్సు"),
    ),
    "farmer": (
        ("farmer", "agriculture", "land", "kisan", "crop"),
        ("किसान", "कृषि", "भूमि", "फसल"),
        ("రైతు", "వ్యవసాయం", "భూమి", "పంట"),
    ),
}

_LOCALIZED_STRINGS: Dict[str, Dict[LanguageCode, str]] = {
    "insufficient_evidence": {
        LanguageCode.EN: (
            "The uploaded documents do not contain enough verified information to answer "
            "this question reliably. Please upload the relevant official notification or scheme guideline."
        ),
        LanguageCode.HI: (
            "अपलोड किए गए दस्तावेजों में इस प्रश्न का विश्वसनीय उत्तर देने के लिए पर्याप्त जानकारी नहीं है। "
            "कृपया संबंधित आधिकारिक अधिसूचना या योजना दिशानिर्देश अपलोड करें।"
        ),
        LanguageCode.TE: (
            "అప్‌లోడ్ చేసిన పత్రాలలో ఈ ప్రశ్నకు నమ్మకమైన సమాధానం ఇవ్వడానికి తగినంత సమాచారం లేదు. "
            "దయచేసి సంబంధిత అధికారిక నోటిఫికేషన్ లేదా పథకం మార్గదర్శకాలను అప్‌లోడ్ చేయండి."
        ),
    },
    "official_header": {
        LanguageCode.EN: "Official Document Statements",
        LanguageCode.HI: "आधिकारिक दस्तावेज़ के कथन",
        LanguageCode.TE: "అధికారిక పత్రం ప్రకటనలు",
    },
    "explanation_header": {
        LanguageCode.EN: "AI Explanation (Simplified)",
        LanguageCode.HI: "AI स्पष्टीकरण (सरल भाषा में)",
        LanguageCode.TE: "AI వివరణ (సులభమైన భాషలో)",
    },
    "contradiction_warning": {
        LanguageCode.EN: (
            "Warning: Conflicting information was detected across the uploaded documents. "
            "Verify the official notification number and effective date before applying."
        ),
        LanguageCode.HI: (
            "चेतावनी: अपलोड किए गए दस्तावेजों में परस्पर विरोधी जानकारी मिली है। "
            "आवेदन करने से पहले आधिकारिक अधिसूचना संख्या और प्रभावी तिथि की पुष्टि करें।"
        ),
        LanguageCode.TE: (
            "హెచ్చరిక: అప్‌లోడ్ చేసిన పత్రాలలో పరస్పర విరుద్ధమైన సమాచారం కనుగొనబడింది. "
            "దరఖాస్తు చేసే ముందు అధికారిక నోటిఫికేషన్ నంబర్ మరియు అమలు తేదీని నిర్ధారించుకోండి."
        ),
    },
    "citizen_intro": {
        LanguageCode.EN: "In simple terms, based strictly on the uploaded document:",
        LanguageCode.HI: "सरल शब्दों में, अपलोड किए गए दस्तावेज़ के आधार पर:",
        LanguageCode.TE: "సులభమైన మాటలలో, అప్‌లోడ్ చేసిన పత్రం ఆధారంగా:",
    },
}


def get_localized_message(key: str, lang: LanguageCode) -> str:
    """Return a localized UI/assistant message for EN/HI/TE."""
    entry = _LOCALIZED_STRINGS.get(key, {})
    return entry.get(lang) or entry.get(LanguageCode.EN, "")


def expand_query_multilingual(query: str) -> List[str]:
    """Expand a user query with cross-lingual EN/HI/TE government terminology.

    Allows Hindi or Telugu questions to retrieve English official notifications
    and vice versa.
    """
    low = query.lower()
    tokens = set(_TOKEN_RE.findall(low))
    expanded_terms: List[str] = []

    for _concept, (en_terms, hi_terms, te_terms) in CONCEPT_GLOSSARY.items():
        all_terms = en_terms + hi_terms + te_terms
        matched = any(
            (term in tokens if len(term) <= 4 and " " not in term else term in low)
            for term in all_terms
        )
        if matched:
            expanded_terms.extend(all_terms[:3])

    # Deduplicate while preserving order
    seen = set()
    unique = []
    for t in expanded_terms:
        if t not in seen:
            seen.add(t)
            unique.append(t)
    return unique


def format_grounded_response(
    official_statements: List[str],
    ai_explanation: str,
    target_lang: LanguageCode,
    has_sufficient_evidence: bool,
    has_contradictions: bool = False,
) -> str:
    """Format a response clearly separating official statements from AI explanation."""
    if not has_sufficient_evidence:
        return get_localized_message("insufficient_evidence", target_lang)

    parts: List[str] = []
    if has_contradictions:
        parts.append(get_localized_message("contradiction_warning", target_lang))

    off_hdr = get_localized_message("official_header", target_lang)
    exp_hdr = get_localized_message("explanation_header", target_lang)

    if official_statements:
        bullets = "\n".join(f"- {stmt}" for stmt in official_statements)
        parts.append(f"**{off_hdr}:**\n{bullets}")

    if ai_explanation:
        parts.append(f"**{exp_hdr}:**\n{ai_explanation}")

    return "\n\n".join(parts).strip()
