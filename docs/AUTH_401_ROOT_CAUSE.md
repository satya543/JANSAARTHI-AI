# JANSAARTHI-AI — HTTP 401 Root Cause Analysis

**Date:** 2026-12-26  
**Branch:** `feature/v3-platform-transformation`  
**Reported Error:** `Request failed with status code 401` on citizen login page (`/login`)

---

## 1. Exact Failing Endpoint & Source

- **Failing Request:** `POST http://localhost:8000/api/v1/auth/login`
- **Failure Sources Identified (4 compounding defects):**

### Defect A — Unregistered Demo Credentials + Missing `frontend/.env`
- `frontend/.env` did not exist, so `USE_MOCK_API` in `frontend/src/services/api.js` evaluated to `false`.
- `frontend/src/pages/LoginPage.jsx` still pre-filled mock demo credentials (`ramesh.citizen@example.in` / `password123`) as form `defaultValues`.
- Submitting sent those credentials to the live FastAPI backend → live Supabase Auth rejected them with **HTTP 401** (`invalid_credentials`).

### Defect B — Axios Interceptor Ignored FastAPI's `detail` Field
- FastAPI returns `{"detail": "Invalid email or password", "error_code": "invalid_credentials"}`.
- `frontend/src/services/api.js` only checked `error.response?.data?.error?.message || error.response?.data?.message || error.message`.
- Because `detail` was ignored, Axios fell back to its raw HTTP error string: **`"Request failed with status code 401"`**.

### Defect C — `AuthContext.jsx` Token & Profile Response Mismatch (Post-Login 401)
- FastAPI `/api/v1/auth/login` and `/api/v1/auth/register` return `access_token` (not `token`).
- `frontend/src/context/AuthContext.jsx` read `res.token` → stored `"undefined"` in `localStorage` → sent `Authorization: Bearer undefined` on subsequent requests → guaranteed **HTTP 401**.
- FastAPI `GET /api/v1/auth/me` and `PATCH /api/v1/users/me` return a flat `UserOut` object (not `{ user: ... }`), whereas `AuthContext.jsx` read `res.user`.

### Defect D — Live Supabase Table & Column Mismatch (`users` vs `profiles`)
- Live Supabase (`https://dmnvahgyinxkbvhtkckz.supabase.co`) has table **`public.profiles`** (verified via PostgREST OpenAPI), **not** `public.users` (`404`).
- Live `public.profiles` columns are: `id, full_name, email, phone, state, district, annual_income, category, occupation, preferred_language, created_at, updated_at` (no `role` or `is_active` columns).
- `backend/app/integrations/supabase/gateway.py` only allowed `"users"` in `ALLOWED_TABLES`, and `backend/app/repositories/users.py` queried `"users"`.
- In addition, `backend/app/integrations/supabase/auth.py` uses JWKS (`ES256`, verified live at `/auth/v1/.well-known/jwks.json`), which is compatible with modern Supabase asymmetric signing keys.

---

## 2. Verification of Fixes Implemented
1. **`frontend/src/services/api.js`:** Parse FastAPI `detail` + `error_code`, map 401/403/429/500 to human-readable messages, prevent leaking invalid tokens, attach `Authorization: Bearer <token>` only to backend API requests, and clear invalid tokens on 401.
2. **`frontend/src/context/AuthContext.jsx`:** Support `access_token || token` and flat `UserOut` payloads; expose explicit auth states (`INITIALIZING`, `UNAUTHENTICATED`, `AUTHENTICATED`, `SESSION_EXPIRED`, `ERROR`); prevent protected API calls before initialization completes.
3. **`frontend/src/pages/LoginPage.jsx`:** Remove hardcoded mock credentials from `defaultValues`; show clear classified error alerts and link to OTP/registration flows.
4. **`frontend/src/pages/RegisterPage.jsx`:** Align payload keys (`full_name`) and password validation with backend Pydantic rules (min 8 chars, at least 1 letter & 1 digit).
5. **`backend/app/integrations/supabase/gateway.py` & `backend/app/repositories/users.py`:** Add `TABLE_ALIASES` (`"users": "profiles"`, `"document_checklists": "checklists"`) and include all V3 tables in `ALLOWED_TABLES`.
6. **`backend/app/services/auth_service.py`:** Handle `profiles` schema cleanly without crashing on absent `role` / `is_active` columns; derive server-side `admin` role strictly from `app_metadata` / `admin_emails` / DB profile.
