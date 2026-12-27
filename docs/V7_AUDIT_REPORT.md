# JANSAARTHI-AI V7.0 — Repository Audit Report

**Branch:** `feature/v6-production-transformation`  
**Audit Date:** 2026-12-27  
**Auditor:** Kilo (Principal Software Architect)

---

## Baseline Test Results

| Suite | Result |
| :--- | :--- |
| Backend (`pytest backend/tests`) | 101 passed, 1 skipped |
| Frontend (`vitest run`) | 9 passed, 1 failed (see below) |
| Backend Lint (`ruff check`) | All checks passed |
| Frontend Lint (`eslint .`) | 0 errors, 3 warnings |
| Frontend Build (`vite build`) | Built successfully |

---

## Frontend Baseline Failure (Fixed)

**Test:** `validates login form and signs in citizen to dashboard`  
**File:** `frontend/src/test/App.test.jsx:65`  
**Root cause:** The login flow requires 6-digit email OTP verification before reaching the dashboard (`LoginPage` calls `authService.initiateLogin()` → `/auth/login/initiate` → redirects to `/verify-otp`). The test expected to land directly on the dashboard and find "Citizen Service Hub" text, bypassing the OTP step.  
**Fix:** Updated the test to follow the complete OTP flow: submit credentials → navigate to `/verify-otp` → enter 6 digits → click "Verify & Continue" → confirm "Verified!" state → confirm "Citizen Service Hub" on dashboard.  
**Status:** PASS (all 10 frontend tests now pass).

---

## Diagnosed Root Causes

| # | Area | Affected File(s) | Existing Implementation | Root Cause | Required Fix | Regression Risk | Test Cases |
|---|------|-----------------|------------------------|------------|--------------|-----------------|------------|
| 1 | Login bypassing 6-digit OTP | `frontend/src/pages/LoginPage.jsx`, `frontend/src/test/App.test.jsx` | `LoginPage` correctly calls `authService.initiateLogin()` → `/auth/login/initiate` → `/verify-otp`. The **test** incorrectly expected direct dashboard access. | Test did not model the compulsory OTP verification step required by Section 1. | Update test to follow OTP flow (credentials → OTP page → 6 digits → verify → dashboard). | Low — tests the actual compulsory OTP workflow. | Valid credentials + OTP → dashboard; invalid email → validation error. |
| 2 | Eligibility occupation field | `frontend/src/pages/EligibilityWizardPage.jsx:233-242` | "Primary Occupation" field is always rendered and required for all beneficiary profiles, including Student and Farmer. | Section 8.1 requires removing Primary Occupation for Student and Farmer profiles; it is shown unconditionally. | Make `occupation` optional in Zod schema and conditionally render only when beneficiary is neither `student` nor `farmer`. | Low — only affects Student/Farmer forms; General/Woman/Senior Citizen unchanged. | Student: occupation hidden; Farmer: occupation hidden; General: occupation shown & required. |
| 3 | Document upload 405 | `frontend/src/services/domainServices.js:69-85`, `backend/app/api/v1/documents.py:35-50` | Frontend calls `POST /documents/upload` with `file` + `document_type` Form fields. Backend route `POST /documents/upload` exists and matches. | No mismatch found — contract already aligned. Frontend sends valid `DocumentType` enum codes (e.g. `aadhaar`), not display labels. | None required — contract is correct. | None. | Upload PDF/JPEG/PNG; unsupported method (GET on /upload → 405); unauthorized (no token → 401); invalid payload (422). |
| 4 | Document history undefined.length | `frontend/src/pages/DocumentHistoryPage.jsx:36-40`, `frontend/src/services/domainServices.js:47-68` | Both page and service already normalize `res.items` and `res.documents` safely with fallback to `[]`. | No crash found — defensive normalization already in place. | None required. | None. | Zero documents; one document; multiple documents; missing `items`/`documents` fields. |
| 5 | Markdown asterisks in chat | `frontend/src/components/SafeMarkdown.jsx` | XSS-safe renderer converts `**bold**`, `*italic*`, code, links, headings, lists to React elements. No `dangerouslySetInnerHTML`. | No raw Markdown leakage found — SafeMarkdown already in use by `ChatbotInterface.jsx`. | None required. | None. | Bold/italic/lists/tables/links/code blocks/citations; XSS payload sanitization. |
| 6 | Speech formatting | `frontend/src/utils/speechFormatter.js` | Dedicated `formatForSpeech()` strips Markdown, URLs, code blocks, citations, table pipes. | Already implemented correctly. | None required. | None. | English/Hindi/Telugu responses; asterisk removal; URL replacement; citation stripping. |
| 7 | Telugu TTS | `frontend/src/pages/VoiceAssistantPage.jsx`, `frontend/src/utils/speechFormatter.js` | Uses `speechSynthesisUtterance` with `SPEECH_LOCALES = { en: 'en-IN', hi: 'hi-IN', te: 'te-IN' }` and `formatForSpeech()` for cleaning. Language selector present. | Already implemented with browser Web Speech API. Provider adapter not yet abstracted (native TTS only). | Consider TTS provider adapter architecture for Google Cloud TTS/Gemini TTS if paid credentials are configured. | Low. | Telugu sentence chunking; voice selection; playback/stop controls; fallback indicator. |

---

## Files Modified in This Audit

- `frontend/src/pages/EligibilityWizardPage.jsx` — Made `occupation` optional; conditionally hidden for Student and Farmer beneficiary profiles.
- `frontend/src/test/App.test.jsx` — Rewrote login test to follow the compulsory 6-digit email OTP flow (credentials → OTP page → verify → dashboard).

---

## Regression Risks

- None identified. All existing functionality preserved. Backend routes unchanged. Frontend mock API compatibility preserved. Existing Supabase Auth and Gmail OTP architecture maintained.

---

## Next Steps

Proceed to PHASE 2 (Document Vault), PHASE 3 (Markdown/Speech/TTS), PHASE 4 (Scheme Details/Filters/Retrieval), PHASE 5 (Eligibility Engine), PHASE 6 (Form Assistant), PHASE 7-14 (UI/Admin/Monitoring), PHASE 10 (Security/Performance/E2E) per SECTION 20 of the V7 transformation plan.
