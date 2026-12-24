"""Tests for 15-field document intelligence and 5-way contradiction detection."""

from __future__ import annotations

from jansaarthi_ai.schemas import ContradictionClassification


def test_document_intelligence_extracts_all_fields_with_provenance(ai_service):
    processed, _ = ai_service.ingest_and_index_text(
        document_id="doc-intel-1",
        title="AP Post-Matric Scholarship Notification",
        text=(
            "Ministry of Social Justice\n"
            "Notification No. MSJ-2026-88\n"
            "Dated: 2026-06-01\n"
            "Effective from: 2026-07-01\n"
            "Eligible applicants must be residents of Andhra Pradesh.\n"
            "Age between 15 and 35 years.\n"
            "Annual family income limit: Rs. 2,50,000.\n"
            "Benefit: Scholarship assistance up to Rs. 20,000 per year.\n"
            "Required documents: Aadhaar Card, Income Certificate, Bonafide Certificate, Bank Passbook.\n"
            "How to apply: Submit online at https://scholarships.gov.in.\n"
            "Last date to apply: 2026-10-31.\n"
            "Applicant Name: ___________\n"
            "Aadhaar Last4 (mandatory)"
        ),
    )
    report = ai_service.analyze_document(processed.metadata.document_id)
    assert report.scheme_name is not None
    assert report.issuing_authority is not None
    assert report.notification_number is not None and "MSJ-2026-88" in str(report.notification_number.value)
    assert report.publication_date is not None
    assert report.effective_date is not None
    assert len(report.eligibility) >= 1
    assert len(report.age_restrictions) >= 1
    assert len(report.income_limits) >= 1
    assert len(report.benefits) >= 1
    assert len(report.required_documents) >= 3
    assert len(report.application_procedure) >= 1
    assert len(report.important_dates) >= 2
    assert len(report.deadlines) >= 1
    assert len(report.monetary_amounts) >= 2
    assert len(report.form_fields) >= 2
    assert report.deadlines[0].page_number == 1


def test_contradiction_detector_classifies_all_five_categories(ai_service):
    # 1. Actual contradiction (same jurisdiction, no amendment/clarification)
    ai_service.ingest_and_index_text(
        document_id="ctr-a",
        text="Annual family income limit: Rs. 2,00,000. Deadline: 2026-09-30.",
        jurisdiction="Central / All India",
    )
    ai_service.ingest_and_index_text(
        document_id="ctr-b",
        text="Annual family income limit: Rs. 3,00,000. Deadline: 2026-10-31.",
        jurisdiction="Central / All India",
    )
    r_actual = ai_service.detect_contradictions(["ctr-a", "ctr-b"])
    assert r_actual.newest_auto_overrides is False
    assert r_actual.actual_contradictions_count >= 1

    # 2. Policy update (amendment + effective dates)
    ai_service.ingest_and_index_text(
        document_id="upd-a",
        text="Annual family income limit: Rs. 2,00,000.",
        effective_date="2025-04-01",
    )
    ai_service.ingest_and_index_text(
        document_id="upd-b",
        text="In modification of prior circular, revised annual family income limit: Rs. 2,50,000.",
        effective_date="2026-04-01",
    )
    r_update = ai_service.detect_contradictions(["upd-a", "upd-b"])
    assert r_update.policy_updates_count >= 1
    assert all(f.classification == ContradictionClassification.POLICY_UPDATE for f in r_update.findings)

    # 3. Clarification / corrigendum
    ai_service.ingest_and_index_text(
        document_id="clr-a",
        text="Annual family income limit: Rs. 2,50,000.",
    )
    ai_service.ingest_and_index_text(
        document_id="clr-b",
        text="Corrigendum clarification: annual family income limit: Rs. 2,50,000 excluding allowances. Deadline: 2026-11-15.",
    )
    r_clr = ai_service.detect_contradictions(["clr-a", "clr-b"])
    assert r_clr.clarifications_count >= 1

    # 4. Different jurisdiction
    ai_service.ingest_and_index_text(
        document_id="jur-ap",
        text="Annual family income limit: Rs. 2,00,000.",
        jurisdiction="Andhra Pradesh",
    )
    ai_service.ingest_and_index_text(
        document_id="jur-ts",
        text="Annual family income limit: Rs. 2,50,000.",
        jurisdiction="Telangana",
    )
    r_jur = ai_service.detect_contradictions(["jur-ap", "jur-ts"])
    assert r_jur.jurisdiction_differences_count >= 1

    # 5. Different effective period (without explicit amendment keyword)
    ai_service.ingest_and_index_text(
        document_id="eff-1",
        text="Annual family income limit: Rs. 1,50,000.",
        effective_date="2024-04-01",
    )
    ai_service.ingest_and_index_text(
        document_id="eff-2",
        text="Annual family income limit: Rs. 2,50,000.",
        effective_date="2026-04-01",
    )
    r_eff = ai_service.detect_contradictions(["eff-1", "eff-2"])
    assert r_eff.effective_period_differences_count >= 1
