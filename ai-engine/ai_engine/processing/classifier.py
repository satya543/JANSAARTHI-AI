"""Rule-assisted document classifier for Indian government & citizen documents."""

from __future__ import annotations

import re
from typing import Dict, Tuple

from ai_engine.models.schemas import DocumentType


_CLASSIFICATION_RULES: Tuple[Tuple[DocumentType, Tuple[str, ...]], ...] = (
    (
        DocumentType.GOVERNMENT_NOTIFICATION,
        (
            "government notification",
            "gazette",
            "g.o.ms",
            "g.o.rt",
            "notification no",
            "office memorandum",
            "circular no",
            "ministry of",
            "department of",
            "अधिसूचना",
            "ప్రభుత్వ ఉత్తర్వు",
        ),
    ),
    (
        DocumentType.SCHEME_GUIDELINE,
        (
            "operational guidelines",
            "scheme guidelines",
            "eligibility criteria",
            "pm-kisan",
            "ayushman bharat",
            "beneficiary",
            "योजना",
            "పథకం",
        ),
    ),
    (
        DocumentType.APPLICATION_FORM,
        (
            "application form",
            "applicant name",
            "father's name",
            "signature of applicant",
            "declare that",
            "आवेदन पत्र",
            "దరఖాస్తు ఫారం",
        ),
    ),
    (
        DocumentType.AADHAAR,
        ("aadhaar", "unique identification authority", "uidai", "आधार", "ఆధార్"),
    ),
    (
        DocumentType.PAN,
        ("permanent account number", "income tax department", "pan card", "पैन"),
    ),
    (
        DocumentType.INCOME_CERTIFICATE,
        (
            "income certificate",
            "annual family income",
            "tahsildar",
            "आय प्रमाण पत्र",
            "ఆదాయ ధృవీకరణ",
        ),
    ),
    (
        DocumentType.CASTE_CERTIFICATE,
        (
            "caste certificate",
            "scheduled caste",
            "scheduled tribe",
            "other backward",
            "जाति प्रमाण पत्र",
            "కులం ధృవీకరణ",
        ),
    ),
    (
        DocumentType.RATION_CARD,
        ("ration card", "civil supplies", "nfsa", "राशन कार्ड", "రేషన్ కార్డు"),
    ),
    (
        DocumentType.LAND_RECORD,
        ("land record", "khatauni", "pahani", "ror", "patta", "survey no"),
    ),
)


def classify_document(text: str, file_name: str = "") -> DocumentType:
    """Classify an uploaded document into a known government or citizen category."""
    combined = f"{file_name}\n{text}".lower()
    header = combined[:600]
    scores: Dict[DocumentType, int] = {}

    for doc_type, keywords in _CLASSIFICATION_RULES:
        score = sum(1 for kw in keywords if kw in combined)
        # Header matches are strong signals (prevents "Required Documents: Aadhaar, Patta"
        # inside a notification from misclassifying the notification as an identity doc).
        header_hits = sum(1 for kw in keywords if kw in header)
        score += header_hits * 2
        if score > 0:
            scores[doc_type] = score

    # Boost Aadhaar if 12-digit Aadhaar pattern appears alongside UIDAI/DOB/Gender
    if re.search(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b", combined) and (
        "dob" in combined or "year of birth" in combined or "male" in combined or "female" in combined
    ):
        scores[DocumentType.AADHAAR] = scores.get(DocumentType.AADHAAR, 0) + 3

    if not scores:
        return DocumentType.OTHER

    return max(scores.items(), key=lambda item: item[1])[0]
