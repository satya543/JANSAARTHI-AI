"""Shared synthetic fixtures for JANSAARTHI-AI tests."""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from prometheus_client import CollectorRegistry

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.eligibility.app import create_eligibility_app
from backend.eligibility.models import (
    AddressInfo,
    BankDetails,
    DisabilityInfo,
    ExtractedField,
    SupportingDocument,
    UserProfile,
)
from backend.eligibility.schemes_catalog import build_reference_schemes
from backend.monitoring.metrics import JanSaarthiMetrics, create_metrics

FIXED_REF_DATE = date(2026, 12, 23)


@pytest.fixture
def reference_date() -> date:
    return FIXED_REF_DATE


@pytest.fixture
def schemes() -> dict:
    return build_reference_schemes()


@pytest.fixture
def eligible_farmer_profile() -> UserProfile:
    return UserProfile(
        user_id="user-farmer-001",
        full_name="Ramesh Kumar",
        date_of_birth=date(1985, 5, 10),
        gender="male",
        annual_family_income_inr=145000,
        state="Andhra Pradesh",
        district="Guntur",
        residence_type="rural",
        occupation="farmer",
        owns_agricultural_land=True,
        land_holding_hectares=1.8,
        is_income_tax_payer=False,
        is_government_employee=False,
        mobile_number="+919876543210",
        email="ramesh.kumar@example.in",
        aadhaar_last4="4321",
        address=AddressInfo(
            line1="12 Main Road",
            village_or_city="Tenali",
            district="Guntur",
            state="Andhra Pradesh",
            pin_code="522201",
        ),
        bank_details=BankDetails(
            account_holder_name="Ramesh Kumar",
            account_number_last4="8899",
            ifsc_code="SBIN0001234",
            bank_name="State Bank of India",
            is_aadhaar_seeded=True,
        ),
    )


@pytest.fixture
def farmer_documents() -> list[SupportingDocument]:
    return [
        SupportingDocument(
            document_id="doc-id-001",
            document_type="aadhaar_card",
            display_name="Aadhaar Card",
            issue_date=date(2020, 1, 10),
            verified_by_user=True,
            extraction_confidence=0.97,
            extracted_fields={
                "full_name": "Ramesh Kumar",
                "date_of_birth": "1985-05-10",
                "state": "Andhra Pradesh",
            },
        ),
        SupportingDocument(
            document_id="doc-land-001",
            document_type="pattadar_passbook",
            display_name="Pattadar Passbook",
            issue_date=date(2024, 3, 15),
            verified_by_user=True,
            extraction_confidence=0.92,
            extracted_fields={
                "full_name": "Ramesh Kumar",
                "state": "Andhra Pradesh",
            },
        ),
        SupportingDocument(
            document_id="doc-bank-001",
            document_type="bank_passbook",
            display_name="Bank Passbook",
            issue_date=date(2023, 6, 1),
            verified_by_user=True,
            extraction_confidence=0.95,
            extracted_fields={
                "full_name": "Ramesh Kumar",
            },
        ),
    ]


@pytest.fixture
def student_profile() -> UserProfile:
    return UserProfile(
        user_id="user-student-001",
        full_name="Ananya Rao",
        date_of_birth=date(2005, 8, 20),
        gender="female",
        annual_family_income_inr=250000,  # Exact boundary value
        state="Telangana",
        district="Hyderabad",
        occupation="student",
        education_level="undergraduate",
        currently_enrolled=True,
        social_category="obc",
        mobile_number="9123456789",
        email="ananya.rao@example.edu.in",
        bank_details=BankDetails(
            account_holder_name="Ananya Rao",
            account_number_last4="2233",
            ifsc_code="HDFC0000456",
        ),
    )


@pytest.fixture
def disability_profile() -> UserProfile:
    return UserProfile(
        user_id="user-pwd-001",
        full_name="Kiran Verma",
        date_of_birth=date(1990, 2, 14),
        state="Maharashtra",
        district="Pune",
        bpl_card_holder=True,
        mobile_number="9988776655",
        disability=DisabilityInfo(
            voluntarily_supplied=True,
            has_disability=True,
            disability_type="locomotor",
            disability_percentage=80.0,  # Exact boundary value
            udid_available=True,
        ),
        bank_details=BankDetails(
            account_holder_name="Kiran Verma",
            account_number_last4="5544",
            ifsc_code="ICIC0000789",
        ),
    )


@pytest.fixture
def low_confidence_income_doc() -> SupportingDocument:
    return SupportingDocument(
        document_id="doc-inc-low",
        document_type="income_certificate",
        issue_date=date(2026, 6, 1),
        verified_by_user=False,
        extraction_confidence=0.62,
        extracted_fields={"annual_family_income_inr": 250000},
        field_details=[
            ExtractedField(
                field_name="annual_family_income_inr",
                value=250000,
                confidence=0.62,
                source_page=1,
                needs_manual_verification=True,
            )
        ],
    )


@pytest.fixture
def isolated_metrics() -> JanSaarthiMetrics:
    return create_metrics(registry=CollectorRegistry())


@pytest.fixture
def api_client(isolated_metrics: JanSaarthiMetrics) -> TestClient:
    app = create_eligibility_app(metrics=isolated_metrics)
    return TestClient(app)
