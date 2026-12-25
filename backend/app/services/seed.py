"""Seed scheme catalogue used for development/demo and tests.

The data is intentionally kept in one module so Laptop 3 can align UI cards
and the AI module can index the same scheme codes/slugs.
"""

from __future__ import annotations

from typing import Any

from app.repositories.schemes import SchemeRepository
from app.utils.time import utcnow

SCHEME_SEED: list[dict[str, Any]] = [
    {
        "slug": "pm-kisan",
        "name": "Pradhan Mantri Kisan Samman Nidhi (PM-KISAN)",
        "description": "Income support of Rs 6,000 per year to eligible landholding farmer families, paid in three equal instalments.",
        "category": "Agriculture",
        "ministry": "Ministry of Agriculture and Farmers Welfare",
        "state": "central",
        "benefits": [
            "Rs 6,000 per year in three instalments of Rs 2,000",
            "Direct Benefit Transfer to the beneficiary bank account",
        ],
        "eligibility_criteria": {
            "min_age": 18,
            "max_age": None,
            "genders": None,
            "categories": None,
            "max_annual_income": None,
            "occupations": ["farmer", "agriculture"],
            "states": ["all"],
            "requires_student": None,
            "requires_farmer": True,
            "min_disability_percentage": None,
        },
        "required_documents": [
            {"code": "aadhaar", "name": "Aadhaar card", "description": "Identity and address proof", "required": True},
            {"code": "land_record", "name": "Land ownership record", "description": "Recent land record / khatauni", "required": True},
            {"code": "bank_passbook", "name": "Bank passbook", "description": "Account details for DBT", "required": True},
        ],
        "application_url": "https://pmkisan.gov.in",
        "apply_mode": "online",
        "deadline": None,
        "tags": ["farmer", "income support", "agriculture", "dbt"],
        "is_active": True,
    },
    {
        "slug": "ayushman-bharat-pmjay",
        "name": "Ayushman Bharat PM-JAY",
        "description": "Health insurance cover of Rs 5 lakh per family per year for secondary and tertiary care hospitalisation.",
        "category": "Health",
        "ministry": "Ministry of Health and Family Welfare",
        "state": "central",
        "benefits": [
            "Rs 5 lakh annual health cover per family",
            "Cashless treatment at empanelled hospitals",
            "No cap on family size or age",
        ],
        "eligibility_criteria": {
            "min_age": 0,
            "max_age": None,
            "genders": None,
            "categories": ["general", "obc", "sc", "st", "ews"],
            "max_annual_income": 300000,
            "occupations": None,
            "states": ["all"],
            "requires_student": None,
            "requires_farmer": None,
            "min_disability_percentage": None,
        },
        "required_documents": [
            {"code": "aadhaar", "name": "Aadhaar card", "description": "Identity proof", "required": True},
            {"code": "ration_card", "name": "Ration card", "description": "Family eligibility proof", "required": True},
        ],
        "application_url": "https://pmjay.gov.in",
        "apply_mode": "online",
        "deadline": None,
        "tags": ["health", "insurance", "hospital", "medical"],
        "is_active": True,
    },
    {
        "slug": "pmay-gramin",
        "name": "Pradhan Mantri Awas Yojana - Gramin",
        "description": "Pucca house assistance for rural households without a pucca house, including basic amenities.",
        "category": "Housing",
        "ministry": "Ministry of Rural Development",
        "state": "central",
        "benefits": [
            "Assistance up to Rs 1.20 lakh for house construction",
            "Rs 12,000 for toilet construction",
            "Wage support under MGNREGA",
        ],
        "eligibility_criteria": {
            "min_age": 18,
            "max_age": None,
            "genders": None,
            "categories": None,
            "max_annual_income": 300000,
            "occupations": None,
            "states": ["all"],
            "requires_student": None,
            "requires_farmer": None,
            "min_disability_percentage": None,
        },
        "required_documents": [
            {"code": "aadhaar", "name": "Aadhaar card", "description": "Identity proof", "required": True},
            {"code": "income_certificate", "name": "Income certificate", "description": "Proof of annual family income", "required": True},
            {"code": "bank_passbook", "name": "Bank passbook", "description": "Account details for DBT", "required": True},
        ],
        "application_url": "https://pmayg.nic.in",
        "apply_mode": "online",
        "deadline": None,
        "tags": ["housing", "rural", "house", "gramin"],
        "is_active": True,
    },
    {
        "slug": "national-scholarship-portal",
        "name": "National Scholarship Portal (NSP) Scholarship",
        "description": "Merit and means-based scholarships for students from SC, ST, OBC, minority and EWS communities.",
        "category": "Education",
        "ministry": "Ministry of Education",
        "state": "central",
        "benefits": [
            "Tuition fee reimbursement and maintenance allowance",
            "Scholarships for pre-matric and post-matric students",
        ],
        "eligibility_criteria": {
            "min_age": 10,
            "max_age": 35,
            "genders": None,
            "categories": ["sc", "st", "obc", "general", "ews"],
            "max_annual_income": 450000,
            "occupations": ["student"],
            "states": ["all"],
            "requires_student": True,
            "requires_farmer": None,
            "min_disability_percentage": None,
        },
        "required_documents": [
            {"code": "aadhaar", "name": "Aadhaar card", "description": "Identity proof", "required": True},
            {"code": "marksheet", "name": "Previous year marksheet", "description": "Academic record", "required": True},
            {"code": "income_certificate", "name": "Income certificate", "description": "Family income proof", "required": True},
            {"code": "caste_certificate", "name": "Caste certificate", "description": "Category certificate", "required": False},
        ],
        "application_url": "https://scholarships.gov.in",
        "apply_mode": "online",
        "deadline": None,
        "tags": ["scholarship", "education", "student", "scholarships.gov.in", "nsp"],
        "is_active": True,
    },
    {
        "slug": "atal-pension-yojana",
        "name": "Atal Pension Yojana (APY)",
        "description": "Guaranteed pension scheme for citizens aged 18-40, especially unorganised sector workers.",
        "category": "Pension",
        "ministry": "Ministry of Finance",
        "state": "central",
        "benefits": [
            "Guaranteed minimum pension of Rs 1,000 to Rs 5,000 per month after age 60",
            "Government co-contribution for eligible subscribers",
        ],
        "eligibility_criteria": {
            "min_age": 18,
            "max_age": 40,
            "genders": None,
            "categories": None,
            "max_annual_income": None,
            "occupations": None,
            "states": ["all"],
            "requires_student": None,
            "requires_farmer": None,
            "min_disability_percentage": None,
        },
        "required_documents": [
            {"code": "aadhaar", "name": "Aadhaar card", "description": "Identity and age proof", "required": True},
            {"code": "bank_passbook", "name": "Bank passbook", "description": "Savings account details", "required": True},
        ],
        "application_url": "https://www.npscra.nsdl.co.in",
        "apply_mode": "online",
        "deadline": None,
        "tags": ["pension", "unorganised", "savings", "APY"],
        "is_active": True,
    },
    {
        "slug": "pm-ujjwala-yojana",
        "name": "Pradhan Mantri Ujjwala Yojana (PMUY)",
        "description": "Free LPG connections to women from below poverty line households.",
        "category": "Energy",
        "ministry": "Ministry of Petroleum and Natural Gas",
        "state": "central",
        "benefits": [
            "Free LPG connection with first refill and stove",
            "Reduced health hazards from cooking smoke",
        ],
        "eligibility_criteria": {
            "min_age": 18,
            "max_age": None,
            "genders": ["female"],
            "categories": ["sc", "st", "obc", "general", "ews"],
            "max_annual_income": 200000,
            "occupations": None,
            "states": ["all"],
            "requires_student": None,
            "requires_farmer": None,
            "min_disability_percentage": None,
        },
        "required_documents": [
            {"code": "aadhaar", "name": "Aadhaar card", "description": "Identity proof of applicant", "required": True},
            {"code": "ration_card", "name": "Ration card / BPL card", "description": "Family eligibility proof", "required": True},
            {"code": "bank_passbook", "name": "Bank passbook", "description": "Account details", "required": True},
        ],
        "application_url": "https://www.pmuy.gov.in",
        "apply_mode": "online",
        "deadline": None,
        "tags": ["lpg", "women", "energy", "ujjwala", "cooking gas"],
        "is_active": True,
    },
]


async def seed_schemes(db: Any, *, force: bool = False) -> int:
    """Insert the default scheme catalogue if the collection is empty."""
    repo = SchemeRepository(db)
    existing = await repo.count()
    if existing > 0 and not force:
        return 0
    now = utcnow()
    docs = []
    for scheme in SCHEME_SEED:
        doc = dict(scheme)
        doc["created_at"] = now
        doc["updated_at"] = now
        docs.append(doc)
    return await repo.insert_many(docs)
