# JANSAARTHI-AI — HTTP 401 Auth Repair & Server Startup Report

**Date:** 2026-12-26  
**Branch:** `feature/v3-platform-transformation`

---

## 1. Original Error
`Request failed with status code 401` shown on the citizen login page (`/login`).

## 2. Actual Root Causes (Verified Against Live Code & Live Supabase)
1. **Unregistered demo credentials + missing `frontend/.env`:** `frontend/.env` did not exist (`USE_MOCK_API=false`), while `LoginPage.jsx` pre-filled fake demo credentials (`ramesh.citizen@example.in` / `password123`). Submitting hit live Supabase Auth and returned HTTP 401 (`invalid_credentials`).
2. **Axios interceptor ignored FastAPI's `detail` field:** `frontend/src/services/api.js` checked `error.response?.data?.error?.message || error.response?.data?.message || error.message`, missing FastAPI's `detail` key and displaying raw `"Request failed with status code 401"`.
3. **`AuthContext.jsx` response shape mismatch (post-login 401):** Read `res.token` instead of `res.access_token || res.token` (storing `"undefined"` in `localStorage` and sending `Authorization: Bearer undefined`), and read `res.user` instead of flat `UserOut` on `GET /api/v1/auth/me`.
4. **Live Supabase table mismatch (`users` vs `profiles`):** Live Supabase (`https://dmnvahgyinxkbvhtkckz.supabase.co`) has table **`public.profiles`** (14 tables total, `users` returns HTTP `404`), and `public.profiles` does not have `role` or `is_active` columns.
5. **Localhost vs `127.0.0.1` CORS origin:** Added `http://127.0.0.1:5173` and `http://127.0.0.1:3000` to default `cors_allow_origins`.

## 3. Supabase & JWT Findings
- Frontend and backend both point to the same project: `https://dmnvahgyinxkbvhtkckz.supabase.co`.
- Live Supabase JWKS (`/auth/v1/.well-known/jwks.json`) returns `200 OK` with **`ES256`** signing key.
- `SupabaseAuthAdapter.verify_access_token` uses `PyJWKClient` for `ES256` asymmetric verification (signature, issuer, audience=`authenticated`, exp, sub).
- Browser-safe `frontend/.env` created (gitignored; contains **only** `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY`, `VITE_API_BASE_URL`, `VITE_USE_MOCK_API=false` — no secrets).

## 4. Changes Implemented
- [docs/AUTH_401_ROOT_CAUSE.md](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/docs/AUTH_401_ROOT_CAUSE.md): Exact failing endpoint and root-cause evidence.
- [frontend/src/services/api.js](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/frontend/src/services/api.js): Classified 401/403/429/503 error messages using FastAPI `detail` + `error_code`; skips attaching stale tokens to public auth routes; strips `"undefined"`/`"null"` tokens.
- [frontend/src/context/AuthContext.jsx](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/frontend/src/context/AuthContext.jsx): Explicit `AUTH_STATUS` states (`INITIALIZING`, `UNAUTHENTICATED`, `AUTHENTICATED`, `SESSION_EXPIRED`, `ERROR`), `access_token || token` extraction, flat `UserOut` handling, and `full_name` normalization on registration.
- [frontend/src/pages/LoginPage.jsx](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/frontend/src/pages/LoginPage.jsx): Removed hardcoded mock demo credentials from `defaultValues`.
- [backend/app/integrations/supabase/gateway.py](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/backend/app/integrations/supabase/gateway.py): Added `TABLE_ALIASES` (`"users": "profiles"`, `"document_checklists": "checklists"`) and allowed all V3 tables.
- [backend/app/services/auth_service.py](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/backend/app/services/auth_service.py) & [backend/app/core/deps.py](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/backend/app/core/deps.py): Handled `public.profiles` cleanly when `role`/`is_active` columns are absent.
- [backend/app/core/config.py](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/backend/app/core/config.py): Added `127.0.0.1:5173` & `127.0.0.1:3000` to `cors_allow_origins`.
- [frontend/.env.example](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/frontend/.env.example) & [stop-dev.bat](file:///c:/Users/J%20SATYA/JANSAARTHI-AI/stop-dev.bat): Added browser-safe env template and safe stop script.

## 5. Verification & Test Results

| Check | Result |
|---|---|
| Backend pytest (`backend/tests`) | **101 passed, 1 skipped** |
| Ruff lint (`backend ai-engine tests`) | **All checks passed** |
| Frontend ESLint | **0 errors** (3 fast-refresh warnings) |
| Frontend Vitest (`npm run test`) | **10 passed (10)** |
| Frontend Build (`npm run build`) | **Built cleanly (`dist/`)** |
| Live Backend `/health` | **200 OK** (`"database":"connected"`, `"database_backend":"supabase"`) |
| Live Backend `/docs` | **200 OK** |
| Live `/api/v1/auth/me` (no token) | **401** (`Authentication credentials were not provided`) |
| Live `/api/v1/auth/login` (invalid creds) | **401** (`Invalid email or password`) |
| Live CORS preflight (`localhost:5173`) | **200 OK** |
| Live Frontend `http://127.0.0.1:5173/` | **200 OK** |

## 6. Remaining Blockers
- **Live Authorized Citizen Account Login:** `public.profiles` currently has `0` rows; manual sign-in/registration with a real email account is required to complete interactive dashboard & browser-reload verification. (No synthetic credentials were invented.)
- **Migration `004_v3_platform_tables.sql`:** Apply in Supabase SQL Editor to enable DB-backed OTP records, multi-worker rate limiting, form drafts, AI usage logs, and monitoring alerts.

## 7. Windows Commands
- **Start Backend:** `.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000`
- **Start Frontend:** `cd frontend; npm run dev`
- **Start Both:** `.\start-dev.bat`
- **Stop Both:** `.\stop-dev.bat`
