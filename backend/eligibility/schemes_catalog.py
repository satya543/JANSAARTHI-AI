"""Normalized reference catalog of government schemes for JANSAARTHI-AI.

NOTE: These entries are structured reference definitions for engine operation,
integration, and testing. Before citing dates or amounts in production,
official portal circulars should be re-verified and updated in MongoDB `schemes`.
"""

from __future__ import annotations

from datetime import date

from backend.eligibility.models import (
    ApplicationWindow,
    DocumentRequirement,
    EligibilityRule,
    EvidenceReference,
    RuleOperator,
    RuleSeverity,
    SchemeBenefit,
    SchemeDefinition,
    SourceStatus,
)


def build_reference_schemes() -> dict[str, SchemeDefinition]:
    """Return normalized reference scheme definitions keyed by `scheme_id`."""
    schemes = [
        SchemeDefinition(
            scheme_id="pm-kisan",
            name="PM-KISAN Samman Nidhi",
            short_name="PM-KISAN",
            ministry_or_department="Ministry of Agriculture & Farmers Welfare",
            government_level="central",
            category="agriculture",
            summary="Direct income support of INR 6,000 per year for eligible landholding farmer families.",
            applicable_states=["ALL"],
            income_limit_inr=None,
            income_limit_note="No fixed rupee ceiling; excludes institutional landholders and income-tax payers.",
            min_age=18,
            max_age=None,
            benefits=[
                SchemeBenefit(
                    benefit_type="cash_transfer",
                    summary="INR 6,000 per year in three equal installments of INR 2,000.",
                    amount_inr=6000,
                    frequency="annual",
                )
            ],
            application_window=ApplicationWindow(
                is_rolling=True,
                status_note="Open continuously via PM-KISAN portal and CSCs.",
                source_status=SourceStatus.VERIFIED,
            ),
            application_procedure=[
                "Verify land ownership records (RoR/Khatauni) with state revenue portal.",
                "Ensure Aadhaar-seeded active bank account.",
                "Submit farmer registration draft via PM-KISAN portal or nearest CSC.",
                "Complete e-KYC verification and track approval by state nodal officer.",
            ],
            official_portal_url="https://pmkisan.gov.in",
            rules=[
                EligibilityRule(
                    rule_id="pmk-age",
                    label="Minimum age of 18 years",
                    description="Applicant must be at least 18 years old.",
                    field="age",
                    operator=RuleOperator.GTE,
                    value=18,
                    missing_hint="Provide your date of birth or age.",
                    evidence=[
                        EvidenceReference(
                            source_title="PM-KISAN Operational Guidelines",
                            source_url="https://pmkisan.gov.in",
                            section_or_clause="Beneficiary Family Definition",
                        )
                    ],
                ),
                EligibilityRule(
                    rule_id="pmk-land",
                    label="Agricultural land ownership",
                    description="Family must own cultivable agricultural land.",
                    field="owns_agricultural_land",
                    operator=RuleOperator.BOOLEAN_IS,
                    value=True,
                    missing_hint="Confirm whether your family owns cultivable agricultural land.",
                    evidence=[
                        EvidenceReference(
                            source_title="PM-KISAN Operational Guidelines",
                            source_url="https://pmkisan.gov.in",
                            section_or_clause="Eligibility Criteria",
                        )
                    ],
                ),
                EligibilityRule(
                    rule_id="pmk-occupation",
                    label="Farmer occupation",
                    description="Applicant occupation should be agriculture/farming.",
                    field="occupation",
                    operator=RuleOperator.IN,
                    value=["farmer", "agriculture", "cultivator"],
                    severity=RuleSeverity.ADVISORY,
                    missing_hint="Specify your primary occupation.",
                ),
                EligibilityRule(
                    rule_id="pmk-no-tax",
                    label="Not an income tax payer",
                    description="Income tax payers in the last assessment year are excluded.",
                    field="is_income_tax_payer",
                    operator=RuleOperator.BOOLEAN_IS,
                    value=False,
                    missing_hint="Confirm whether you paid income tax in the last assessment year.",
                    evidence=[
                        EvidenceReference(
                            source_title="PM-KISAN Exclusion Criteria",
                            source_url="https://pmkisan.gov.in",
                            section_or_clause="Higher Economic Status Exclusions",
                        )
                    ],
                ),
                EligibilityRule(
                    rule_id="pmk-no-govt",
                    label="Not a serving/retired government employee",
                    description="Serving or retired government employees (except Multi Tasking Staff/Class IV/Group D) are generally excluded.",
                    field="is_government_employee",
                    operator=RuleOperator.BOOLEAN_IS,
                    value=False,
                    missing_hint="Confirm whether you are a government employee.",
                    evidence=[
                        EvidenceReference(
                            source_title="PM-KISAN Exclusion Criteria",
                            source_url="https://pmkisan.gov.in",
                            section_or_clause="Institutional & Service Exclusions",
                        )
                    ],
                ),
            ],
            required_documents=[
                DocumentRequirement(
                    document_type="identity_proof",
                    display_name="Identity Proof (Aadhaar / Voter ID)",
                    description="Government-issued proof of identity for e-KYC.",
                    mandatory=True,
                    accepted_alternatives=["aadhaar_card", "voter_id"],
                    issuing_authority="UIDAI / Election Commission of India",
                ),
                DocumentRequirement(
                    document_type="land_ownership_record",
                    display_name="Agricultural Land Ownership Record (RoR / Khatauni)",
                    description="State revenue record showing cultivable land ownership.",
                    mandatory=True,
                    accepted_alternatives=["ror_extract", "khatauni", "pattadar_passbook"],
                    issuing_authority="State Revenue Department",
                ),
                DocumentRequirement(
                    document_type="bank_passbook",
                    display_name="Bank Account Passbook / Cancelled Cheque",
                    description="Active bank account linked to Aadhaar for Direct Benefit Transfer.",
                    mandatory=True,
                    accepted_alternatives=["cancelled_cheque", "bank_statement"],
                    issuing_authority="Scheduled Bank",
                ),
                DocumentRequirement(
                    document_type="residence_proof",
                    display_name="Address / Residence Proof",
                    description="Optional supporting proof if address differs from identity proof.",
                    mandatory=False,
                    accepted_alternatives=["ration_card", "utility_bill"],
                ),
            ],
            required_application_fields=[
                "full_name",
                "date_of_birth",
                "state",
                "district",
                "mobile_number",
                "owns_agricultural_land",
                "land_holding_hectares",
                "bank_details.ifsc_code",
                "bank_details.account_number_last4",
                "aadhaar_last4",
            ],
            source_references=[
                EvidenceReference(
                    source_title="PM-KISAN Official Portal",
                    source_url="https://pmkisan.gov.in",
                    source_status=SourceStatus.VERIFIED,
                )
            ],
            last_verified_date=date(2025, 1, 15),
        ),
        SchemeDefinition(
            scheme_id="nsp-post-matric-scholarship",
            name="National Post-Matric Scholarship (Reference)",
            short_name="Post-Matric Scholarship",
            ministry_or_department="Ministry of Social Justice & Empowerment / NSP",
            government_level="central",
            category="education",
            summary="Financial assistance for eligible students pursuing post-matriculation studies.",
            applicable_states=["ALL"],
            income_limit_inr=250000,
            income_limit_note="Reference ceiling of INR 2,50,000 annual family income for SC/OBC post-matric categories.",
            min_age=15,
            max_age=35,
            benefits=[
                SchemeBenefit(
                    benefit_type="scholarship",
                    summary="Tuition/compulsory fee reimbursement plus academic maintenance allowance.",
                    amount_inr=None,
                    frequency="annual",
                    notes="Exact amount varies by course group and hosteller vs day-scholar status.",
                )
            ],
            application_window=ApplicationWindow(
                is_rolling=False,
                open_date=date(2026, 7, 1),
                close_date=date(2026, 10, 31),
                academic_or_fiscal_year="2026-27",
                status_note="Annual NSP portal cycle; verify exact state closing date.",
                source_status=SourceStatus.CONFLICTING,
            ),
            application_procedure=[
                "Complete One-Time Registration (OTR) on National Scholarship Portal.",
                "Select scheme and enter institution & course details.",
                "Upload income certificate, caste/category certificate (if applicable), and bonafide certificate.",
                "Obtain institute-level verification before state nodal approval.",
            ],
            official_portal_url="https://scholarships.gov.in",
            rules=[
                EligibilityRule(
                    rule_id="nsp-age",
                    label="Age between 15 and 35 years",
                    description="Student applicant age must fall within 15 to 35 years.",
                    field="age",
                    operator=RuleOperator.AGE_BETWEEN,
                    value=[15, 35],
                    missing_hint="Provide your date of birth or age.",
                ),
                EligibilityRule(
                    rule_id="nsp-income",
                    label="Annual family income <= INR 2,50,000",
                    description="Combined annual family income must not exceed INR 2,50,000.",
                    field="annual_family_income_inr",
                    operator=RuleOperator.LTE,
                    value=250000,
                    missing_hint="Provide your annual family income in INR.",
                    evidence=[
                        EvidenceReference(
                            source_title="NSP Post-Matric Scholarship Guidelines",
                            source_url="https://scholarships.gov.in",
                            section_or_clause="Income Ceiling",
                        )
                    ],
                ),
                EligibilityRule(
                    rule_id="nsp-education",
                    label="Post-matric education level",
                    description="Must be enrolled in Class 11, Class 12, diploma, undergraduate, or postgraduate studies.",
                    field="education_level",
                    operator=RuleOperator.IN,
                    value=[
                        "higher_secondary",
                        "diploma",
                        "undergraduate",
                        "postgraduate",
                        "phd",
                    ],
                    missing_hint="Specify your current education level.",
                ),
                EligibilityRule(
                    rule_id="nsp-enrolled",
                    label="Currently enrolled in recognized institution",
                    description="Applicant must be actively enrolled in a recognized school, college, or university.",
                    field="currently_enrolled",
                    operator=RuleOperator.BOOLEAN_IS,
                    value=True,
                    missing_hint="Confirm whether you are currently enrolled in a recognized institution.",
                ),
                EligibilityRule(
                    rule_id="nsp-category",
                    label="Eligible category or EWS",
                    description="Applicant belongs to SC, ST, OBC, or EWS category (scheme-specific tracks apply).",
                    field="social_category",
                    operator=RuleOperator.IN,
                    value=["sc", "st", "obc", "ews"],
                    missing_hint="Provide your social category if applicable to this scholarship.",
                ),
            ],
            required_documents=[
                DocumentRequirement(
                    document_type="identity_proof",
                    display_name="Identity Proof (Aadhaar / Student ID)",
                    description="Government-issued identity document.",
                    mandatory=True,
                    accepted_alternatives=["aadhaar_card", "passport"],
                ),
                DocumentRequirement(
                    document_type="income_certificate",
                    display_name="Family Income Certificate",
                    description="Latest annual family income certificate issued by competent authority.",
                    mandatory=True,
                    issuing_authority="Tehsildar / Revenue Officer",
                    max_validity_days=365,
                ),
                DocumentRequirement(
                    document_type="bonafide_certificate",
                    display_name="Bonafide Student / Enrollment Certificate",
                    description="Current academic year enrollment certificate from the institution.",
                    mandatory=True,
                    issuing_authority="Head of Educational Institution",
                    max_validity_days=365,
                ),
                DocumentRequirement(
                    document_type="category_certificate",
                    display_name="Caste / Category Certificate",
                    description="Required for SC, ST, OBC, or EWS applicants.",
                    mandatory=True,
                    issuing_authority="Sub-Divisional Magistrate / Tehsildar",
                    condition_note="Applies to SC/ST/OBC/EWS category tracks.",
                ),
                DocumentRequirement(
                    document_type="marksheet",
                    display_name="Previous Qualifying Examination Marksheet",
                    description="Marksheet of the last completed academic examination.",
                    mandatory=True,
                ),
                DocumentRequirement(
                    document_type="bank_passbook",
                    display_name="Student Bank Passbook",
                    description="Bank account details for DBT disbursement.",
                    mandatory=True,
                    accepted_alternatives=["bank_statement"],
                ),
                DocumentRequirement(
                    document_type="fee_receipt",
                    display_name="Current Year Fee Receipt",
                    description="Optional supporting fee receipt for tuition reimbursement claims.",
                    mandatory=False,
                ),
            ],
            required_application_fields=[
                "full_name",
                "date_of_birth",
                "state",
                "annual_family_income_inr",
                "education_level",
                "currently_enrolled",
                "social_category",
                "mobile_number",
                "email",
                "bank_details.ifsc_code",
            ],
            source_references=[
                EvidenceReference(
                    source_title="National Scholarship Portal",
                    source_url="https://scholarships.gov.in",
                    source_status=SourceStatus.VERIFIED,
                )
            ],
            conflicting_fields={
                "application_window.close_date": (
                    "State nodal offices frequently publish extended closing dates differing from the central portal date."
                )
            },
            unavailable_fields=["benefits.exact_amount_inr"],
            last_verified_date=date(2025, 2, 1),
        ),
        SchemeDefinition(
            scheme_id="divyangjan-disability-pension",
            name="Indira Gandhi National Disability Pension Scheme (IGNDPS)",
            short_name="IGNDPS",
            ministry_or_department="Ministry of Rural Development (NSAP)",
            government_level="central",
            category="social_security",
            summary="Monthly pension support for BPL citizens with severe or multiple disabilities.",
            applicable_states=["ALL"],
            income_limit_inr=None,
            income_limit_note="Applicant must belong to a Below Poverty Line (BPL) household as per state norms.",
            min_age=18,
            max_age=79,
            benefits=[
                SchemeBenefit(
                    benefit_type="pension",
                    summary="Central contribution of INR 300/month (may be topped up by respective state governments).",
                    amount_inr=300,
                    frequency="monthly",
                    notes="State top-up amounts vary across states and UTs.",
                )
            ],
            application_window=ApplicationWindow(
                is_rolling=True,
                status_note="Applications accepted year-round via local Panchayat/Block/Urban Local Body.",
                source_status=SourceStatus.VERIFIED,
            ),
            application_procedure=[
                "Obtain BPL household verification details and valid disability certificate (>=80%).",
                "Prepare draft application for Gram Panchayat / Municipal Office / UMANG portal.",
                "Submit documents to Block/Tehsil Social Welfare Officer for verification.",
            ],
            official_portal_url="https://nsap.nic.in",
            rules=[
                EligibilityRule(
                    rule_id="igndps-age",
                    label="Age between 18 and 79 years",
                    description="Applicant must be aged 18 to 79 years.",
                    field="age",
                    operator=RuleOperator.AGE_BETWEEN,
                    value=[18, 79],
                    missing_hint="Provide your date of birth or age.",
                ),
                EligibilityRule(
                    rule_id="igndps-bpl",
                    label="Below Poverty Line (BPL) household",
                    description="Applicant must belong to a BPL household.",
                    field="bpl_card_holder",
                    operator=RuleOperator.BOOLEAN_IS,
                    value=True,
                    missing_hint="Confirm whether your household holds a valid BPL card/status.",
                ),
                EligibilityRule(
                    rule_id="igndps-disability-present",
                    label="Voluntarily disclosed disability status",
                    description="Applicable only when applicant voluntarily discloses a disability.",
                    field="disability.has_disability",
                    operator=RuleOperator.BOOLEAN_IS,
                    value=True,
                    missing_hint=(
                        "Disability status is optional and voluntarily supplied; provide it only if you wish to assess this scheme."
                    ),
                ),
                EligibilityRule(
                    rule_id="igndps-disability-pct",
                    label="Severe disability (>= 80%)",
                    description="Published IGNDP criteria specify 80% or higher severe/multiple disability.",
                    field="disability.disability_percentage",
                    operator=RuleOperator.GTE,
                    value=80,
                    missing_hint="Provide your certified disability percentage (if voluntarily disclosed).",
                    evidence=[
                        EvidenceReference(
                            source_title="NSAP IGNDPS Guidelines",
                            source_url="https://nsap.nic.in",
                            section_or_clause="Severity Threshold",
                        )
                    ],
                ),
            ],
            required_documents=[
                DocumentRequirement(
                    document_type="identity_proof",
                    display_name="Identity Proof (Aadhaar / Voter ID)",
                    description="Proof of identity and age.",
                    mandatory=True,
                    accepted_alternatives=["aadhaar_card", "voter_id"],
                ),
                DocumentRequirement(
                    document_type="disability_certificate",
                    display_name="Disability Certificate / UDID Card",
                    description="Certificate issued by authorized medical board showing >=80% disability.",
                    mandatory=True,
                    accepted_alternatives=["udid_card"],
                    issuing_authority="District Medical Board / UDID Authority",
                    condition_note="Required only for applicants applying under disability pension.",
                ),
                DocumentRequirement(
                    document_type="bpl_card",
                    display_name="BPL Card / Poverty Line Proof",
                    description="State-issued BPL ration card or household poverty verification.",
                    mandatory=True,
                    accepted_alternatives=["ration_card"],
                ),
                DocumentRequirement(
                    document_type="bank_passbook",
                    display_name="Bank / Post Office Passbook",
                    description="Active account for monthly pension DBT.",
                    mandatory=True,
                ),
            ],
            required_application_fields=[
                "full_name",
                "date_of_birth",
                "state",
                "district",
                "bpl_card_holder",
                "disability.has_disability",
                "disability.disability_percentage",
                "bank_details.ifsc_code",
                "mobile_number",
            ],
            source_references=[
                EvidenceReference(
                    source_title="NSAP Official Guidelines",
                    source_url="https://nsap.nic.in",
                    source_status=SourceStatus.VERIFIED,
                )
            ],
            last_verified_date=date(2025, 1, 20),
        ),
        SchemeDefinition(
            scheme_id="ap-annadata-state-support",
            name="Andhra Pradesh Farmer Input Support (State Reference)",
            short_name="AP Farmer Support",
            ministry_or_department="Department of Agriculture, Govt. of Andhra Pradesh",
            government_level="state",
            category="agriculture",
            summary="Illustrative state-specific farmer income support scheme restricted to Andhra Pradesh residents.",
            applicable_states=["Andhra Pradesh"],
            income_limit_inr=200000,
            income_limit_note="Illustrative reference ceiling for state-level comparison testing.",
            min_age=18,
            max_age=75,
            benefits=[
                SchemeBenefit(
                    benefit_type="cash_transfer",
                    summary="Annual input assistance supplement for eligible resident farmers.",
                    amount_inr=12500,
                    frequency="annual",
                    notes="Reference figure for comparison demo; verify latest state GO.",
                )
            ],
            application_window=ApplicationWindow(
                is_rolling=False,
                open_date=date(2026, 5, 1),
                close_date=date(2026, 8, 31),
                academic_or_fiscal_year="2026-27",
                source_status=SourceStatus.DRAFT,
            ),
            application_procedure=[
                "Verify state residency and land records at local Rythu Bharosa Kendra / Village Secretariat.",
                "Upload income certificate and land passbook.",
                "Await district agriculture officer verification.",
            ],
            official_portal_url=None,
            rules=[
                EligibilityRule(
                    rule_id="apfs-state",
                    label="Resident of Andhra Pradesh",
                    description="Applicant must reside in Andhra Pradesh.",
                    field="state",
                    operator=RuleOperator.EQ,
                    value="Andhra Pradesh",
                    missing_hint="Provide your state of residence.",
                ),
                EligibilityRule(
                    rule_id="apfs-age",
                    label="Age between 18 and 75 years",
                    description="Applicant must be aged 18 to 75 years.",
                    field="age",
                    operator=RuleOperator.AGE_BETWEEN,
                    value=[18, 75],
                    missing_hint="Provide your date of birth or age.",
                ),
                EligibilityRule(
                    rule_id="apfs-income",
                    label="Annual family income <= INR 2,00,000",
                    description="Annual family income must not exceed INR 2,00,000.",
                    field="annual_family_income_inr",
                    operator=RuleOperator.LTE,
                    value=200000,
                    missing_hint="Provide your annual family income in INR.",
                ),
                EligibilityRule(
                    rule_id="apfs-land",
                    label="Owns agricultural land",
                    description="Applicant family must own cultivable land in Andhra Pradesh.",
                    field="owns_agricultural_land",
                    operator=RuleOperator.BOOLEAN_IS,
                    value=True,
                    missing_hint="Confirm agricultural land ownership.",
                ),
            ],
            required_documents=[
                DocumentRequirement(
                    document_type="identity_proof",
                    display_name="Identity Proof (Aadhaar)",
                    description="Identity verification document.",
                    mandatory=True,
                    accepted_alternatives=["aadhaar_card"],
                ),
                DocumentRequirement(
                    document_type="residence_proof",
                    display_name="Andhra Pradesh Residence / Domicile Proof",
                    description="Proof of residency in Andhra Pradesh.",
                    mandatory=True,
                    accepted_alternatives=["domicile_certificate", "ration_card"],
                ),
                DocumentRequirement(
                    document_type="land_ownership_record",
                    display_name="Pattadar Passbook / Land Record",
                    description="State revenue land record.",
                    mandatory=True,
                    accepted_alternatives=["pattadar_passbook", "ror_extract"],
                ),
                DocumentRequirement(
                    document_type="income_certificate",
                    display_name="Annual Income Certificate",
                    description="Income certificate confirming annual family income <= INR 2,00,000.",
                    mandatory=True,
                    max_validity_days=365,
                ),
                DocumentRequirement(
                    document_type="bank_passbook",
                    display_name="Bank Account Passbook",
                    description="Active bank account for DBT.",
                    mandatory=True,
                ),
            ],
            required_application_fields=[
                "full_name",
                "date_of_birth",
                "state",
                "district",
                "annual_family_income_inr",
                "owns_agricultural_land",
                "bank_details.ifsc_code",
                "mobile_number",
            ],
            source_references=[
                EvidenceReference(
                    source_title="Reference State Scheme Definition (Verify Latest GO)",
                    source_status=SourceStatus.DRAFT,
                )
            ],
            data_status=SourceStatus.DRAFT,
            unavailable_fields=["official_portal_url"],
            last_verified_date=None,
        ),
    ]
    return {scheme.scheme_id: scheme for scheme in schemes}


REFERENCE_SCHEMES: dict[str, SchemeDefinition] = build_reference_schemes()


def get_scheme_by_id(
    scheme_id: str,
    catalog: dict[str, SchemeDefinition] | None = None,
) -> SchemeDefinition | None:
    """Look up a scheme definition from a custom catalog or built-in reference catalog."""
    active_catalog = catalog if catalog is not None else REFERENCE_SCHEMES
    return active_catalog.get(scheme_id)


def load_scheme_from_record(record: dict) -> SchemeDefinition:
    """Convert a Supabase/PostgreSQL `schemes` row dict into a validated `SchemeDefinition`."""
    return SchemeDefinition.from_record(record, id_field="scheme_id")


def load_scheme_from_mongo(doc: dict) -> SchemeDefinition:
    """Legacy alias: convert a dict document into a validated `SchemeDefinition`."""
    return SchemeDefinition.from_mongo_doc(doc, id_field="scheme_id")
