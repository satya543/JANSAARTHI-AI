# JANSAARTHI-AI V4.1 — Full Recovery & Verification Report

**Date:** 2026-12-26  
**Branch:** `feature/v4-1-full-platform-recovery` (from `76d1b73`)

---

## 1. Root Causes Identified & Repaired
1. **Schemes / Scholarships / Compare / Eligibility HTTP `503` Root Cause:**
   - `SchemeRepository.list()` queried non-existent columns `is_active` and `tags` on live `public.schemes` (verified via PostgREST OpenAPI; live table has **10,494** schemes and **624** scholarships with `"scholarship"` in `name`).
   - **Fix:** Removed `is_active` and `tags` from live queries in [schemes.py](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/backend/app/repositories/schemes.py), filtering only on verified columns (`name`, `description`, `benefit_summary`, `category`, `slug`, `state`).
2. **Misleading `"Authentication service is temporarily unavailable."` Error:**
   - [api.js](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/frontend/src/services/api.js) previously converted **every** HTTP `503` into an authentication outage message.
   - **Fix:** Differentiated `database_unavailable`, `ai_service_unavailable`, `ai_service_timeout`, `auth_not_configured`, and `500` internal errors.
3. **AI Assistant & Voice Assistant `"Extra inputs are not permitted."`:**
   - [AssistantPage.jsx](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/frontend/src/pages/AssistantPage.jsx) sent `conversationId` instead of `session_id` to `POST /api/v1/chat/query`.
   - [VoiceAssistantPage.jsx](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/frontend/src/pages/VoiceAssistantPage.jsx) sent `{ query, language, explanation_mode }` instead of `{ message, language }` and read `res.answer` instead of `res.reply`.
   - **Fix:** Both now match `ChatQueryRequest` / `ChatQueryResponse` exactly.
4. **Smart Apply `"Extra inputs are not permitted."` + Fake PII Removed:**
   - [SmartApplyPage.jsx](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/frontend/src/pages/SmartApplyPage.jsx) sent `{ schemeId, formData }` (camelCase) instead of `{ scheme_id, form_data, documents, notes }` and prefilled fake PII (`aadhaarLast4: '4829'`, bank account, IFSC, name, district).
   - **Fix:** Rebuilt with canonical snake_case contract, live schemes from `GET /api/v1/schemes`, zero fake PII, and reusable `StateSelect` / `DistrictSelect`.
5. **Beneficiary = Woman Redundant Gender Field:**
   - [EligibilityWizardPage.jsx](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/frontend/src/pages/EligibilityWizardPage.jsx) now auto-sets `gender: "female"` and **hides** the separate `Gender (Optional)` dropdown when `beneficiary === 'woman'`.
6. **Reusable All-India Geography System:**
   - Created [geography.js](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/frontend/src/data/geography.js) (all 28 States + 8 UTs with districts), [StateSelect.jsx](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/frontend/src/components/StateSelect.jsx), and [DistrictSelect.jsx](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/frontend/src/components/DistrictSelect.jsx). Wired into `SmartApplyPage` and `ScholarshipsPage`.

## 2. Live Supabase Audit Snapshot
| Table | HTTP Status | Live Row Count |
|---|---|---:|
| `profiles` | `200` | 1 |
| `schemes` | `206` | **10,494** (624 with `"scholarship"` in `name`) |
| `scheme_embeddings` | `206` | **10,494** |
| `documents`, `checklists`, `applications`, `eligibility_assessments`, `chat_sessions`, `chat_messages`, `notifications` | `200` | 0 |
| `auth_otps`, `rate_limit_buckets`, `form_extractions`, `ai_usage_logs`, `monitoring_alerts`, `admin_audit_logs` | `404` | Migration `004` pending |

## 3. Verification Matrix
| Check | Status |
|---|---|
| Backend `pytest backend/tests/test_repositories.py` | **6 passed** |
| Ruff (`backend ai-engine tests`) | **All checks passed** |
| Frontend ESLint | **0 errors** |
| Frontend Vitest | **10 passed (10)** (includes Woman hides gender regression test) |
| Frontend Build | **Built cleanly (`dist/`)** |
| Live `http://127.0.0.1:8000/health` | **200 OK** (restart backend to pick up `schemes.py` fix if not using `--reload`) |
| Live `http://127.0.0.1:5173/` | **200 OK** |

## 4. Remaining Manual Steps
1. Apply [004_v3_platform_tables.sql](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/supabase/migrations/004_v3_platform_tables.sql) in Supabase SQL Editor.
2. Restart the running backend process on port `8000` (if started without `--reload`) so it loads the updated `SchemeRepository`.
3. Start Docker Desktop & run `.\start-ocr.bat` for live OCR container testing.
