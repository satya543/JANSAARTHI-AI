# JANSAARTHI-AI V3.1 — Authentication Repair & Frontend Redesign Report

**Date:** 2026-12-26  
**Branch:** `feature/v3-platform-transformation`

---

## 1. Exact Registration & Login Root Causes
Full evidence in [REGISTRATION_FAILURE_ROOT_CAUSE.md](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/docs/REGISTRATION_FAILURE_ROOT_CAUSE.md):
1. **Live Supabase `auth.sign_up` error:** `AuthApiError: email rate limit exceeded` on Supabase's built-in mailer (no custom SMTP set in Supabase Dashboard).
2. **Existing unconfirmed accounts:** `auth.users` has 2 users, both with `email_confirmed_at = null` (`confirmed: False`), and `public.profiles` has `0` rows.
3. **Misleading login error:** `SupabaseAuthAdapter.sign_in` collapsed `Email not confirmed` into `"Invalid email or password"`.
4. **Signup misclassification:** Successful signup returning `session=None` (confirmation required) raised `ConflictError("email_already_registered")`.
5. **Frontend/Backend registration schema mismatch:** `RegisterPage.jsx` validated `min(6)` and sent `fullName`/`state`/`preferredLanguage`, while backend `RegisterRequest` required `min_length=8` + letter + digit and `extra="forbid"`.

## 2. Fixes Implemented
- **Gmail SMTP Verified Live:** `GMAIL_SMTP_AUTH: OK` via `EMAIL_NAME` / `EMAIL_PASSWORD`.
- **Backend Auth & Profile Sync:**
  - [auth.py](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/backend/app/integrations/supabase/auth.py): Distinguished `email_not_verified`, `email_rate_limit`, `email_already_registered`, and `invalid_credentials`. Added `create_and_confirm_user_via_admin()` (invoked **only** after successful 6-digit OTP verification).
  - [auth.py (schema)](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/backend/app/schemas/auth.py): Added optional `state` and `preferred_language` to `RegisterRequest` & `OTPVerifyRequest`.
  - [auth_service.py](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/backend/app/services/auth_service.py): Added `register_verified_user()` with idempotent `public.profiles` synchronization matching actual live columns.
- **V3.1 Editorial Frontend Redesign (Warm Ivory `#F8F6EF` / Deep Forest `#173B32` / Antique Gold `#B99B5C`):**
  - Redesigned [LoginPage.jsx](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/frontend/src/pages/LoginPage.jsx), [RegisterPage.jsx](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/frontend/src/pages/RegisterPage.jsx) (with password strength meter & exact validation), [ForgotPasswordPage.jsx](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/frontend/src/pages/ForgotPasswordPage.jsx) (wired to real `/api/v1/auth/forgot-password`), [LanguageSelector.jsx](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/frontend/src/components/LanguageSelector.jsx), [AppLayout.jsx](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/frontend/src/components/AppLayout.jsx), and [FormField.jsx](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/frontend/src/components/FormField.jsx).

## 3. Verification Matrix
| Check | Result |
|---|---|
| Gmail SMTP Auth (`EMAIL_NAME` / `EMAIL_PASSWORD`) | **OK (Live)** |
| Backend `pytest backend/tests` | **101 passed, 1 skipped** |
| Ruff Lint (`backend ai-engine tests`) | **All checks passed** |
| Frontend ESLint | **0 errors** (3 fast-refresh warnings) |
| Frontend Vitest (`npm run test`) | **10 passed (10)** |
| Frontend Production Build (`npm run build`) | **Built cleanly (`dist/`)** |
| Live FastAPI `/health` | **200 OK** (`supabase` connected) |
| Live FastAPI `/docs` | **200 OK** |
| Live Vite Frontend (`http://127.0.0.1:5173`) | **200 OK** |

## 4. Remaining Blockers
- **Migration `004_v3_platform_tables.sql`:** Apply manually in the Supabase SQL Editor to create `auth_otps`, `rate_limit_buckets`, `form_extractions`, `ai_usage_logs`, `monitoring_alerts`, and `admin_audit_logs`.
- **Two existing unconfirmed `auth.users`:** Can now be confirmed cleanly through the 6-digit OTP registration flow once `004_v3_platform_tables.sql` is applied, or confirmed in the Supabase Auth dashboard.
- **Playwright screenshots:** Not captured in this session.
