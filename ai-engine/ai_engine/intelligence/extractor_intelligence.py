"""Structured document intelligence extraction for government notifications & supporting docs."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from ai_engine.models.schemas import (
    DocumentType,
    EligibilityCondition,
    FormField,
    ImportantDate,
    MonetaryLimit,
    NotificationIntelligence,
    ProcessedDocument,
    SupportingDocumentInfo,
)
from ai_engine.security.pii import (
    IDENTITY_DOCUMENT_TYPES,
    OCR_AUTHENTICITY_DISCLAIMER,
    ensure_identity_consent,
)

_MONEY_RE = re.compile(
    r"(?:rs\.?|inr|₹)\s*([\d,]+(?:\.\d+)?)(?:\s*(lakh|crore))?",
    re.IGNORECASE,
)
_DATE_LINE_RE = re.compile(
    r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4})\b",
    re.IGNORECASE,
)

_KNOWN_SUPPORTING_DOCS = (
    ("Aadhaar Card", ("aadhaar", "uidai", "आधार", "ఆధార్")),
    ("PAN Card", ("pan card", "permanent account number", "पैन")),
    ("Income Certificate", ("income certificate", "आय प्रमाण पत्र", "ఆదాయ ధృవీకరణ")),
    ("Caste Certificate", ("caste certificate", "जाति प्रमाण पत्र", "కులం ధృవీకరణ")),
    ("Ration Card", ("ration card", "राशन कार्ड", "రేషన్ కార్డు")),
    ("Bank Passbook / Account Details", ("bank passbook", "bank account", "ifsc")),
    ("Land Record / Patta / Khatauni", ("land record", "patta", "khatauni", "pahani", "ror")),
    ("Passport Size Photograph", ("photograph", "passport size photo")),
    ("Domicile / Residence Certificate", ("domicile", "residence certificate")),
)

_FORM_FIELD_PATTERNS = (
    ("Full Name of Applicant", ("applicant name", "name of applicant", "full name"), "text"),
    ("Father's / Spouse's Name", ("father's name", "husband's name", "guardian name"), "text"),
    ("Date of Birth / Age", ("date of birth", "dob", "age"), "date"),
    ("Gender", ("gender", "sex"), "select"),
    ("Aadhaar Number", ("aadhaar no", "aadhaar number"), "id_number"),
    ("Mobile Number", ("mobile no", "phone number", "contact number"), "phone"),
    ("Annual Family Income (INR)", ("annual income", "family income"), "currency"),
    ("Social Category", ("category", "sc/st/obc", "caste"), "select"),
    ("Bank Account & IFSC", ("account number", "ifsc"), "text"),
    ("Residential Address", ("address", "village", "mandal", "district", "pin code"), "textarea"),
)


def _parse_inr_amount(num_str: str, unit: Optional[str]) -> Optional[float]:
    try:
        base = float(num_str.replace(",", ""))
    except ValueError:
        return None
    if unit:
        u = unit.lower()
        if u == "lakh":
            return base * 100_000
        if u == "crore":
            return base * 10_000_000
    return base


def extract_notification_intelligence(
    doc: ProcessedDocument,
) -> NotificationIntelligence:
    """Extract structured Pydantic NotificationIntelligence from a ProcessedDocument."""
    eligibilities: List[EligibilityCondition] = []
    deadlines: List[ImportantDate] = []
    important_dates: List[ImportantDate] = []
    monetary_limits: List[MonetaryLimit] = []
    procedure_steps: List[str] = []
    form_fields: List[FormField] = []
    seen_fields = set()

    for page in doc.pages:
        for raw_line in page.cleaned_text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            low = line.lower()

            # 1. Eligibility conditions
            if any(
                k in low
                for k in (
                    "eligible",
                    "eligibility",
                    "must be",
                    "should be",
                    "citizen",
                    "resident",
                    "age between",
                    "minimum age",
                    "maximum age",
                    "annual income",
                    "bpl",
                    "farmer",
                    "पात्र",
                    "అర్హ",
                )
            ):
                category = "income" if "income" in low else ("age" if "age" in low else "general")
                eligibilities.append(
                    EligibilityCondition(
                        criterion=line[:140],
                        value=line,
                        category=category,
                        page_number=page.page_number,
                        evidence_snippet=line[:200],
                    )
                )

            # 2. Deadlines & Important dates
            date_match = _DATE_LINE_RE.search(line)
            if date_match:
                date_val = date_match.group(1)
                item = ImportantDate(
                    event=line[:120],
                    date_text=date_val,
                    page_number=page.page_number,
                )
                if any(k in low for k in ("last date", "deadline", "closing", "due date", "before", "अंतिम", "చివరి")):
                    deadlines.append(item)
                else:
                    important_dates.append(item)

            # 3. Monetary limits
            for m in _MONEY_RE.finditer(line):
                raw_amt = m.group(0).strip()
                parsed = _parse_inr_amount(m.group(1), m.group(2))
                monetary_limits.append(
                    MonetaryLimit(
                        label=line[:100],
                        amount_text=raw_amt,
                        amount_inr=parsed,
                        page_number=page.page_number,
                    )
                )

            # 4. Application procedure steps
            if re.match(r"^(?:step\s*\d+|\d+[\.\)])\s+", low) or any(
                k in low for k in ("visit ", "submit ", "apply online", "portal", "upload ")
            ):
                if len(line) >= 12:
                    procedure_steps.append(line[:220])

            # 5. Form fields
            for fname, keywords, ftype in _FORM_FIELD_PATTERNS:
                if fname not in seen_fields and any(kw in low for kw in keywords):
                    seen_fields.add(fname)
                    form_fields.append(
                        FormField(
                            field_name=fname,
                            field_type=ftype,
                            required=True,
                            description=line[:140],
                            page_number=page.page_number,
                        )
                    )

    # Required documents across full text
    full_low = doc.full_cleaned_text.lower()
    required_docs = [
        label for label, keywords in _KNOWN_SUPPORTING_DOCS if any(kw in full_low for kw in keywords)
    ]

    summary = _build_summary(doc, eligibilities, deadlines, monetary_limits)
    citizen_summary = _build_citizen_summary(
        doc, eligibilities, required_docs, deadlines, monetary_limits, procedure_steps
    )

    return NotificationIntelligence(
        document_id=doc.metadata.document_id,
        title=doc.metadata.title,
        document_type=doc.metadata.document_type,
        summary=summary,
        citizen_friendly_summary=citizen_summary,
        eligibility_conditions=eligibilities[:12],
        required_documents=required_docs,
        deadlines=deadlines[:8],
        important_dates=important_dates[:10],
        monetary_limits=monetary_limits[:10],
        application_procedure=procedure_steps[:10],
        form_fields=form_fields,
        warnings=list(doc.warnings),
    )


def extract_supporting_document_info(
    doc: ProcessedDocument,
    user_consent: bool = False,
) -> SupportingDocumentInfo:
    """Extract key fields from a supporting citizen document (Aadhaar/PAN/Income/Caste).

    Enforces explicit user consent and includes the OCR authenticity disclaimer.
    """
    doc_type = doc.metadata.document_type
    if doc_type.value in IDENTITY_DOCUMENT_TYPES:
        ensure_identity_consent(doc_type.value, user_consent=user_consent)

    text = doc.full_cleaned_text
    fields: Dict[str, Any] = {}

    name_m = re.search(r"(?im)^(?:name|applicant\s*name)\s*[:\-]\s*(.+)$", text)
    if name_m:
        fields["holder_name"] = name_m.group(1).strip()

    dob_m = re.search(r"(?i)(?:dob|date of birth|year of birth)\s*[:\-]?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4})", text)
    if dob_m:
        fields["date_of_birth"] = dob_m.group(1).strip()

    # Mask sensitive ID numbers in extracted summary output where appropriate
    aadhaar_m = re.search(r"\b(\d{4})[\s-]?(\d{4})[\s-]?(\d{4})\b", text)
    if aadhaar_m:
        fields["aadhaar_masked"] = f"XXXX-XXXX-{aadhaar_m.group(3)}"

    pan_m = re.search(r"\b([A-Z]{5}\d{4}[A-Z])\b", text)
    if pan_m:
        pan = pan_m.group(1)
        fields["pan_masked"] = f"XXXXX{pan[5:]}"

    income_m = _MONEY_RE.search(text)
    if income_m and doc_type == DocumentType.INCOME_CERTIFICATE:
        fields["annual_income_text"] = income_m.group(0).strip()
        fields["annual_income_inr"] = _parse_inr_amount(income_m.group(1), income_m.group(2))

    cert_m = re.search(r"(?i)(?:certificate\s*no\.?|cert\.?\s*no\.?)\s*[:\-]?\s*([A-Z0-9/\-]{4,30})", text)
    if cert_m:
        fields["certificate_number"] = cert_m.group(1).strip()

    return SupportingDocumentInfo(
        document_type=doc_type,
        consent_verified=True,
        extracted_fields=fields,
        warnings=list(doc.warnings),
        ocr_disclaimer=OCR_AUTHENTICITY_DISCLAIMER,
    )


def _build_summary(
    doc: ProcessedDocument,
    eligibilities: List[EligibilityCondition],
    deadlines: List[ImportantDate],
    monetary_limits: List[MonetaryLimit],
) -> str:
    title = doc.metadata.title or doc.metadata.file_name
    parts = [f"Document '{title}' ({doc.metadata.document_type.value}, {doc.metadata.page_count} page(s))."]
    if doc.metadata.notification_number:
        parts.append(f"Notification/Reference No: {doc.metadata.notification_number}.")
    if doc.metadata.issued_date:
        parts.append(f"Issued Date: {doc.metadata.issued_date}.")
    if eligibilities:
        parts.append(f"Identified {len(eligibilities)} eligibility condition(s).")
    if monetary_limits:
        parts.append(f"Key amount(s): {', '.join(m.amount_text for m in monetary_limits[:3])}.")
    if deadlines:
        parts.append(f"Deadline(s): {', '.join(d.date_text for d in deadlines[:2])}.")
    return " ".join(parts)


def _build_citizen_summary(
    doc: ProcessedDocument,
    eligibilities: List[EligibilityCondition],
    required_docs: List[str],
    deadlines: List[ImportantDate],
    monetary_limits: List[MonetaryLimit],
    procedure_steps: List[str],
) -> str:
    lines = [
        f"Here is a simple breakdown of {doc.metadata.title or doc.metadata.file_name}:"
    ]
    if monetary_limits:
        lines.append(f"- Benefit / Money Limit: {monetary_limits[0].amount_text}")
    if eligibilities:
        lines.append(f"- Who Can Apply: {eligibilities[0].criterion}")
    if required_docs:
        lines.append(f"- Documents Needed: {', '.join(required_docs)}")
    if deadlines:
        lines.append(f"- Last Date to Apply: {deadlines[0].date_text}")
    if procedure_steps:
        lines.append(f"- How to Apply: {procedure_steps[0]}")
    return "\n".join(lines)
