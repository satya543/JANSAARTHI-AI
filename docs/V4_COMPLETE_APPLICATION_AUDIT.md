# JANSAARTHI-AI V4 — Complete Application Audit & API Contract Findings

**Date:** 2026-12-26  
**Branch:** `feature/v4-complete-functional-recovery` (from `d651956`)

## Critical Contract Bugs Discovered & Fixed in V4
1. **Eligibility Page (`"Extra inputs are not permitted."`):**
   - `EligibilityWizardPage.jsx` sent flat `{ age, annualIncome, state, category, occupation }` to `POST /api/v1/eligibility/assess`.
   - Backend `EligibilityAssessRequest` (`extra="forbid"`) expected `{ scheme_id?, profile_override: { ... } }` and returned `{ assessments, total, eligible_count }`, while frontend read `res.eligibleSchemes`.
   - **Fix:** Support canonical structured `EligibilityProfileOverride` fields (age/DOB, annual_family_income/annual_income, gender, state, district, social_category/category, occupation, education_level, rural_urban, is_student, is_farmer, land_ownership, land_holding_acres, owns_house, disability_status, marital_status, beneficiary_categories) and align frontend payload + response rendering completely.
2. **Scheme Comparison (`ComparePage.jsx`):**
   - Hardcoded `MOCK_SCHEMES` buttons, called `POST /engine/schemes/compare` instead of `GET /api/v1/schemes/compare?ids=...`, and read `res.comparison` instead of `res.schemes`.
   - **Fix:** Wire to live `GET /api/v1/schemes` (with live search) and `GET /api/v1/schemes/compare?ids=...`, displaying real comparison rows from Supabase.
3. **Typography & Design System:**
   - Added `Instrument Serif` (display), `Manrope` (UI/headings), `DM Sans` (body), `Noto Sans Telugu`, and `Noto Sans Devanagari`.
