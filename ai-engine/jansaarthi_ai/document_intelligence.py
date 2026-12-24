"""AI Document Intelligence: extracts all 15 structured government fields with page provenance."""

from __future__ import annotations

import re

from jansaarthi_ai.schemas import (
    DocumentIntelligenceReport,
    ExtractedFormField,
    ProcessedDocument,
    ProvenancedField,
)

_AMOUNT_RE = re.compile(
    r"(?:₹|rs\.?|inr)\s*([\d,]+(?:\.\d{1,2})?(?:\s*(?:lakh|crore|thousand))?)",
    re.IGNORECASE,
)
_AGE_RE = re.compile(
    r"(?:age[d]?\s*(?:between\s*\d{1,2}\s*(?:and|to|-)\s*\d{1,2}|\s*(?:of\s*)?(?:at\s*least|minimum|min|maximum|max|below|above|>=|<=|>|<)?\s*\d{1,2})\s*(?:years?|yrs?)?|\d{1,2}\s*(?:to|-)\s*\d{1,2}\s*years?)",
    re.IGNORECASE,
)
_DATE_RE = re.compile(
    r"\b(\d{4}-\d{2}-\d{2}|\d{1,2}[/\-\.]\d{1,2}[/\-\.]\d{2,4}|\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4})\b",
    re.IGNORECASE,
)
_KNOWN_DOC_KEYWORDS: tuple[str, ...] = (
    "aadhaar",
    "pan card",
    "income certificate",
    "caste certificate",
    "category certificate",
    "bonafide certificate",
    "bank passbook",
    "ration card",
    "bpl card",
    "land record",
    "pattadar passbook",
    "khatauni",
    "ror",
    "disability certificate",
    "udid",
    "marksheet",
    "domicile certificate",
    "residence proof",
    "fee receipt",
)
_SENSITIVE_FIELD_KEYWORDS = ("aadhaar", "pan", "bank", "account", "ifsc", "disability", "income", "dob", "birth")


def _extract_form_fields(line: str, page_number: int) -> ExtractedFormField | None:
    match = re.match(
        r"^([A-Za-z][A-Za-z0-9 /\(\)\-]{2,45})\s*[:\-]\s*_{2,}|\b([A-Za-z0-9 ]{3,35})\s*\(mandatory\)",
        line,
        re.IGNORECASE,
    )
    if not match:
        return None
    label = (match.group(1) or match.group(2) or "").strip()
    if not label:
        return None
    key = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")
    is_sensitive = any(k in key for k in _SENSITIVE_FIELD_KEYWORDS)
    field_type = "date" if "date" in key or "dob" in key else ("number" if "income" in key or "age" in key else "text")
    return ExtractedFormField(
        field_name=key,
        label=label,
        field_type=field_type,
        required=True,
        sensitive=is_sensitive,
        page_number=page_number,
    )


def extract_document_intelligence(processed: ProcessedDocument) -> DocumentIntelligenceReport:
    """Extract all 15 required structured fields from a `ProcessedDocument` with page provenance."""
    meta = processed.metadata
    eligibility: list[ProvenancedField] = []
    age_restrictions: list[ProvenancedField] = []
    income_limits: list[ProvenancedField] = []
    benefits: list[ProvenancedField] = []
    required_documents: list[ProvenancedField] = []
    procedure: list[ProvenancedField] = []
    important_dates: list[ProvenancedField] = []
    deadlines: list[ProvenancedField] = []
    monetary_amounts: list[ProvenancedField] = []
    form_fields: list[ExtractedFormField] = []

    seen_docs: set[str] = set()
    seen_fields: set[str] = set()

    for page in processed.pages:
        for raw_line in page.cleaned_text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            low = line.lower()

            # Monetary amounts & income limits
            for amt_match in _AMOUNT_RE.finditer(line):
                amt_text = amt_match.group(0).strip()
                monetary_amounts.append(
                    ProvenancedField(
                        value=amt_text,
                        page_number=page.page_number,
                        evidence_snippet=line[:240],
                    )
                )
                if any(k in low for k in ("income", "ceiling", "limit", "below poverty", "annual")):
                    income_limits.append(
                        ProvenancedField(
                            value=amt_text,
                            page_number=page.page_number,
                            evidence_snippet=line[:240],
                        )
                    )

            # Age restrictions
            for age_match in _AGE_RE.finditer(line):
                age_restrictions.append(
                    ProvenancedField(
                        value=age_match.group(0).strip(),
                        page_number=page.page_number,
                        evidence_snippet=line[:240],
                    )
                )

            # Eligibility statements
            if any(k in low for k in ("eligible", "eligibility", "must be", "applicable to", "excluded", "resident of")):
                eligibility.append(
                    ProvenancedField(
                        value=line[:240],
                        page_number=page.page_number,
                        evidence_snippet=line[:240],
                    )
                )

            # Benefits
            if any(k in low for k in ("benefit", "assistance", "scholarship", "pension", "subsidy", "grant", "installment", "per year", "per month")):
                benefits.append(
                    ProvenancedField(
                        value=line[:240],
                        page_number=page.page_number,
                        evidence_snippet=line[:240],
                    )
                )

            # Required documents
            for kw in _KNOWN_DOC_KEYWORDS:
                if kw in low and kw not in seen_docs:
                    seen_docs.add(kw)
                    required_documents.append(
                        ProvenancedField(
                            value=kw.title(),
                            page_number=page.page_number,
                            evidence_snippet=line[:240],
                        )
                    )

            # Application procedure
            if any(k in low for k in ("how to apply", "apply online", "submit", "register", "portal", "step ", "e-kyc")):
                procedure.append(
                    ProvenancedField(
                        value=line[:240],
                        page_number=page.page_number,
                        evidence_snippet=line[:240],
                    )
                )

            # Dates and deadlines
            for dt_match in _DATE_RE.finditer(line):
                dt_val = dt_match.group(1)
                important_dates.append(
                    ProvenancedField(
                        value=dt_val,
                        page_number=page.page_number,
                        evidence_snippet=line[:240],
                    )
                )
                if any(k in low for k in ("deadline", "last date", "closing date", "close", "on or before", "due date")):
                    deadlines.append(
                        ProvenancedField(
                            value=dt_val,
                            page_number=page.page_number,
                            evidence_snippet=line[:240],
                        )
                    )

            # Form fields
            ff = _extract_form_fields(line, page.page_number)
            if ff and ff.field_name not in seen_fields:
                seen_fields.add(ff.field_name)
                form_fields.append(ff)

    warnings = list(processed.warnings)
    if meta.unreadable_pages:
        warnings.append(f"Unreadable or near-empty pages detected: {meta.unreadable_pages}.")

    scheme_name = (
        ProvenancedField(value=meta.title, page_number=1, evidence_snippet=meta.title)
        if meta.title
        else None
    )
    summary_parts = [
        f"Extracted {len(eligibility)} eligibility condition(s)",
        f"{len(required_documents)} required document(s)",
        f"{len(income_limits)} income limit(s)",
        f"{len(age_restrictions)} age restriction(s)",
        f"{len(deadlines)} deadline(s)",
    ]
    summary = ", ".join(summary_parts) + "."
    citizen_summary = (
        f"This document covers {meta.title or 'a government scheme'}. "
        f"Check the {len(required_documents)} listed document(s), income/age limits, and deadlines carefully before applying."
    )

    return DocumentIntelligenceReport(
        document_id=meta.document_id,
        scheme_name=scheme_name,
        eligibility=eligibility,
        age_restrictions=age_restrictions,
        income_limits=income_limits,
        benefits=benefits,
        required_documents=required_documents,
        application_procedure=procedure,
        important_dates=important_dates,
        deadlines=deadlines,
        monetary_amounts=monetary_amounts,
        form_fields=form_fields,
        issuing_authority=(
            ProvenancedField(value=meta.issuing_authority, page_number=1)
            if meta.issuing_authority
            else None
        ),
        notification_number=(
            ProvenancedField(value=meta.notification_number, page_number=1)
            if meta.notification_number
            else None
        ),
        publication_date=(
            ProvenancedField(value=meta.publication_date, page_number=1)
            if meta.publication_date
            else None
        ),
        effective_date=(
            ProvenancedField(value=meta.effective_date, page_number=1)
            if meta.effective_date
            else None
        ),
        summary=summary,
        citizen_summary=citizen_summary,
        warnings=warnings,
    )
