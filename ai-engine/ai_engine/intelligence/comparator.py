"""Document comparison & contradiction detection engine (old vs. new notifications).

Explicitly identifies source versions, notification numbers, and dates rather
than assuming the newest uploaded file is necessarily the legally applicable one.
"""

from __future__ import annotations

from typing import Dict, List

from ai_engine.intelligence.extractor_intelligence import extract_notification_intelligence
from ai_engine.models.schemas import (
    ComparisonResult,
    ContradictionItem,
    ProcessedDocument,
    VersionComparisonItem,
)

LEGAL_APPLICABILITY_NOTICE = (
    "Legal Applicability Notice: Upload order does NOT determine legal validity. "
    "Always verify the official Notification/G.O. Number, Issued Date, and Effective Date "
    "against the issuing ministry or state gazette."
)


def compare_documents(documents: List[ProcessedDocument]) -> ComparisonResult:
    """Compare two or more processed government notifications/documents."""
    if len(documents) < 2:
        raise ValueError("At least two documents are required for comparison.")

    versions: List[VersionComparisonItem] = []
    intelligences = []

    for doc in documents:
        versions.append(
            VersionComparisonItem(
                document_id=doc.metadata.document_id,
                file_name=doc.metadata.file_name,
                notification_number=doc.metadata.notification_number,
                issued_date=doc.metadata.issued_date,
                effective_date=doc.metadata.effective_date,
                uploaded_at=doc.metadata.processed_at,
            )
        )
        intelligences.append((doc, extract_notification_intelligence(doc)))

    base_doc, base_intel = intelligences[0]
    new_doc, new_intel = intelligences[-1]

    base_req = set(base_intel.required_documents)
    new_req = set(new_intel.required_documents)
    added_requirements = sorted(new_req - base_req)
    removed_requirements = sorted(base_req - new_req)

    contradictions: List[ContradictionItem] = []
    changed_monetary_limits: List[Dict[str, str]] = []
    changed_deadlines: List[Dict[str, str]] = []

    # Compare monetary limits
    base_amounts = {m.amount_text for m in base_intel.monetary_limits}
    new_amounts = {m.amount_text for m in new_intel.monetary_limits}
    if base_amounts and new_amounts and base_amounts != new_amounts:
        changed_monetary_limits.append(
            {
                "document_a": base_doc.metadata.file_name,
                "document_a_amounts": ", ".join(sorted(base_amounts)),
                "document_b": new_doc.metadata.file_name,
                "document_b_amounts": ", ".join(sorted(new_amounts)),
            }
        )
        contradictions.append(
            ContradictionItem(
                topic="Monetary Limit / Benefit Amount",
                document_a_id=base_doc.metadata.document_id,
                document_a_statement=f"{base_doc.metadata.file_name}: {', '.join(sorted(base_amounts))}",
                document_a_page=base_intel.monetary_limits[0].page_number,
                document_b_id=new_doc.metadata.document_id,
                document_b_statement=f"{new_doc.metadata.file_name}: {', '.join(sorted(new_amounts))}",
                document_b_page=new_intel.monetary_limits[0].page_number,
                severity="high",
                note="Check which notification's effective date supersedes the other.",
            )
        )

    # Compare deadlines
    base_deadlines = {d.date_text for d in base_intel.deadlines}
    new_deadlines = {d.date_text for d in new_intel.deadlines}
    if base_deadlines and new_deadlines and base_deadlines != new_deadlines:
        changed_deadlines.append(
            {
                "document_a": base_doc.metadata.file_name,
                "document_a_deadlines": ", ".join(sorted(base_deadlines)),
                "document_b": new_doc.metadata.file_name,
                "document_b_deadlines": ", ".join(sorted(new_deadlines)),
            }
        )
        contradictions.append(
            ContradictionItem(
                topic="Application Deadline",
                document_a_id=base_doc.metadata.document_id,
                document_a_statement=f"{base_doc.metadata.file_name}: {', '.join(sorted(base_deadlines))}",
                document_a_page=base_intel.deadlines[0].page_number,
                document_b_id=new_doc.metadata.document_id,
                document_b_statement=f"{new_doc.metadata.file_name}: {', '.join(sorted(new_deadlines))}",
                document_b_page=new_intel.deadlines[0].page_number,
                severity="high",
                note="Deadlines differ between the compared documents.",
            )
        )

    summary = (
        f"Compared {len(documents)} documents. "
        f"Added required documents: {len(added_requirements)}; "
        f"Removed: {len(removed_requirements)}; "
        f"Contradictions detected: {len(contradictions)}."
    )

    return ComparisonResult(
        versions=versions,
        legal_applicability_notice=LEGAL_APPLICABILITY_NOTICE,
        added_requirements=added_requirements,
        removed_requirements=removed_requirements,
        changed_monetary_limits=changed_monetary_limits,
        changed_deadlines=changed_deadlines,
        contradictions=contradictions,
        summary=summary,
    )
