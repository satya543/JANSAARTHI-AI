"""Government Document Contradiction Detector (Phase 6).

Compares document versions across:
- eligibility_rules
- income_limit
- age_limit
- required_documents
- deadline
- benefits
- instructions

Classifies differences into 5 distinct categories:
1. actual_contradiction
2. policy_update
3. clarification
4. different_jurisdiction
5. different_effective_period

Never assumes the newest uploaded document automatically overrides all previous documents.
"""

from __future__ import annotations

import uuid

from jansaarthi_ai.document_intelligence import extract_document_intelligence
from jansaarthi_ai.schemas import (
    CONTRADICTION_DISCLAIMER,
    ContradictionClassification,
    ContradictionFinding,
    ContradictionReport,
    DocumentIntelligenceReport,
    DocumentMetadata,
    DocumentVersionSummary,
    ProcessedDocument,
)

_CLARIFICATION_MARKERS = ("clarif", "corrigendum", "errata", "for removal of doubts", "addendum")
_UPDATE_MARKERS = ("supersede", "amended", "amendment", "revised", "replaces", "in modification of")


def _classify_difference(
    meta_a: DocumentMetadata,
    meta_b: DocumentMetadata,
    text_a: str,
    text_b: str,
) -> tuple[ContradictionClassification, str, str]:
    """Return `(classification, severity, rationale)` distinguishing real conflicts from updates."""
    jur_a = (meta_a.jurisdiction or "").strip().lower()
    jur_b = (meta_b.jurisdiction or "").strip().lower()
    if jur_a and jur_b and jur_a != jur_b:
        return (
            ContradictionClassification.DIFFERENT_JURISDICTION,
            "low",
            f"Documents cover different jurisdictions ('{meta_a.jurisdiction}' vs '{meta_b.jurisdiction}').",
        )

    eff_a = (meta_a.effective_date or "").strip()
    eff_b = (meta_b.effective_date or "").strip()
    if eff_a and eff_b and eff_a != eff_b:
        combined = f"{text_a}\n{text_b}".lower()
        if any(m in combined for m in _UPDATE_MARKERS):
            return (
                ContradictionClassification.POLICY_UPDATE,
                "medium",
                (
                    f"Explicit policy update/amendment language found with effective dates "
                    f"'{eff_a}' and '{eff_b}'. Verify official superseding scope."
                ),
            )
        return (
            ContradictionClassification.DIFFERENT_EFFECTIVE_PERIOD,
            "medium",
            (
                f"Documents specify different effective periods ('{eff_a}' vs '{eff_b}'). "
                "Applicability depends on which period governs the application."
            ),
        )

    combined = f"{text_a}\n{text_b}".lower()
    if any(m in combined for m in _CLARIFICATION_MARKERS):
        return (
            ContradictionClassification.CLARIFICATION,
            "low",
            "Document text includes clarification/corrigendum/addendum markers rather than a hard conflict.",
        )

    if any(m in combined for m in _UPDATE_MARKERS):
        return (
            ContradictionClassification.POLICY_UPDATE,
            "medium",
            "Document explicitly references revision/amendment; confirm issuing authority and effective date.",
        )

    return (
        ContradictionClassification.ACTUAL_CONTRADICTION,
        "high",
        (
            "Conflicting terms detected without explicit amendment, clarification, jurisdiction, "
            "or effective-period separation. Do not assume either document overrides the other automatically."
        ),
    )


def _first_values(items) -> tuple[set[str], int | None, str]:
    vals = {str(i.value).strip() for i in items if str(i.value).strip()}
    page = items[0].page_number if items else None
    sample = "; ".join(sorted(vals)) if vals else ""
    return vals, page, sample


def _compare_pair(
    doc_a: ProcessedDocument,
    intel_a: DocumentIntelligenceReport,
    doc_b: ProcessedDocument,
    intel_b: DocumentIntelligenceReport,
) -> list[ContradictionFinding]:
    meta_a = doc_a.metadata
    meta_b = doc_b.metadata
    full_a = "\n".join(p.cleaned_text for p in doc_a.pages)
    full_b = "\n".join(p.cleaned_text for p in doc_b.pages)

    classification, severity, base_rationale = _classify_difference(meta_a, meta_b, full_a, full_b)
    findings: list[ContradictionFinding] = []

    categories = [
        ("income_limit", intel_a.income_limits, intel_b.income_limits),
        ("age_limit", intel_a.age_restrictions, intel_b.age_restrictions),
        ("required_documents", intel_a.required_documents, intel_b.required_documents),
        ("deadline", intel_a.deadlines, intel_b.deadlines),
        ("benefits", intel_a.benefits, intel_b.benefits),
        ("eligibility_rules", intel_a.eligibility, intel_b.eligibility),
        ("instructions", intel_a.application_procedure, intel_b.application_procedure),
    ]

    for category, items_a, items_b in categories:
        vals_a, page_a, sample_a = _first_values(items_a)
        vals_b, page_b, sample_b = _first_values(items_b)
        if not vals_a and not vals_b:
            continue
        if vals_a == vals_b:
            continue
        # Only report differences when both documents actually speak to the category,
        # except required_documents/deadlines where an added/dropped item matters.
        if category in {"eligibility_rules", "instructions", "benefits"} and (not vals_a or not vals_b):
            continue

        # Refine normalized comparison for required_documents
        if category == "required_documents":
            norm_a = {v.lower() for v in vals_a}
            norm_b = {v.lower() for v in vals_b}
            if norm_a == norm_b:
                continue

        findings.append(
            ContradictionFinding(
                finding_id=f"ctr-{uuid.uuid4().hex[:8]}",
                category=category,  # type: ignore[arg-type]
                classification=classification,
                document_a_id=meta_a.document_id,
                document_a_value=sample_a[:300] or "(not specified)",
                document_a_page=page_a,
                document_b_id=meta_b.document_id,
                document_b_value=sample_b[:300] or "(not specified)",
                document_b_page=page_b,
                severity=severity,  # type: ignore[arg-type]
                rationale=base_rationale,
            )
        )

    return findings


class ContradictionDetector:
    """Compare two or more government document versions and classify discrepancies."""

    def compare_documents(self, documents: list[ProcessedDocument]) -> ContradictionReport:
        if len(documents) < 2:
            raise ValueError("At least two documents are required for contradiction detection.")

        intel_map = {
            doc.metadata.document_id: extract_document_intelligence(doc) for doc in documents
        }
        summaries = [
            DocumentVersionSummary(
                document_id=doc.metadata.document_id,
                title=doc.metadata.title,
                version=doc.metadata.version,
                publication_date=doc.metadata.publication_date,
                effective_date=doc.metadata.effective_date,
                issuing_authority=doc.metadata.issuing_authority,
                jurisdiction=doc.metadata.jurisdiction,
                source_url=doc.metadata.source_url,
            )
            for doc in documents
        ]

        findings: list[ContradictionFinding] = []
        for i in range(len(documents)):
            for j in range(i + 1, len(documents)):
                doc_a, doc_b = documents[i], documents[j]
                findings.extend(
                    _compare_pair(
                        doc_a=doc_a,
                        intel_a=intel_map[doc_a.metadata.document_id],
                        doc_b=doc_b,
                        intel_b=intel_map[doc_b.metadata.document_id],
                    )
                )

        counts = {c: 0 for c in ContradictionClassification}
        for f in findings:
            counts[f.classification] += 1

        summary = (
            f"Compared {len(documents)} document(s) and found {len(findings)} difference(s): "
            f"{counts[ContradictionClassification.ACTUAL_CONTRADICTION]} actual contradiction(s), "
            f"{counts[ContradictionClassification.POLICY_UPDATE]} policy update(s), "
            f"{counts[ContradictionClassification.CLARIFICATION]} clarification(s), "
            f"{counts[ContradictionClassification.DIFFERENT_JURISDICTION]} jurisdiction difference(s), "
            f"{counts[ContradictionClassification.DIFFERENT_EFFECTIVE_PERIOD]} effective-period difference(s)."
        )

        return ContradictionReport(
            report_id=f"crep-{uuid.uuid4().hex[:10]}",
            documents_compared=summaries,
            findings=findings,
            actual_contradictions_count=counts[ContradictionClassification.ACTUAL_CONTRADICTION],
            policy_updates_count=counts[ContradictionClassification.POLICY_UPDATE],
            clarifications_count=counts[ContradictionClassification.CLARIFICATION],
            jurisdiction_differences_count=counts[ContradictionClassification.DIFFERENT_JURISDICTION],
            effective_period_differences_count=counts[ContradictionClassification.DIFFERENT_EFFECTIVE_PERIOD],
            summary=summary,
            newest_auto_overrides=False,
            legal_disclaimer=CONTRADICTION_DISCLAIMER,
        )
