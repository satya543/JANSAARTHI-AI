# JANSAARTHI-AI V5.0 — Complete Architecture & Runtime Audit

**Date:** 2026-12-26  
**Branch:** `feature/v5-complete-platform-transformation` (branched from `e427ecd`)

---

## 1. Canonical Stack & Verified Live Baseline
- **Frontend:** React 19, Vite 7, Tailwind CSS v4, React Router v7, Axios, React Hook Form, Zod, Recharts, Framer Motion, Lucide React.
- **Backend:** Python 3.12, FastAPI, Pydantic v2, Uvicorn (`backend/app/main.py`).
- **Database:** Hosted Supabase PostgreSQL (`https://dmnvahgyinxkbvhtkckz.supabase.co`), `10,494` schemes, `10,494` `halfvec(1024)` Jina v3 embeddings, `624` scholarships.
- **Canonical AI Engine:** `ai-engine/jansaarthi_ai/` (`JinaEmbeddingService` 1024-dim, `SupabasePgVectorStore` + `match_schemes` RPC, `CrossEncoderReranker` + RRF, `LLMRouter` using `gemini-flash-lite-latest`).
- **OCR:** Dockerized Tesseract OCR 5.5.0 (`docker/ocr-compose.yml`, EN/HI/TE).
- **Monitoring:** Prometheus metrics + Grafana Cloud `remote_write` (Basic Auth verified).

---

## 2. Critical Gaps Found for V5.0 Transformation
1. **Unified Windows Orchestration Missing:** No `start-all.bat`, `start-all.ps1`, `stop-all.bat`, `stop-all.ps1`, `restart-all.bat`, `check-services.ps1`, or `docs/LOCAL_SETUP.md` checking Python/Node/Docker/Supabase/Gemini/Jina/SMTP/Grafana.
2. **Registration & Email OTP Flow Disconnected in `RegisterPage.jsx`:** `RegisterPage.jsx` still called `/auth/register` directly (redirecting to `/dashboard`) instead of `/auth/register/initiate` → `/verify-otp` (6-digit Gmail SMTP OTP) → `/auth/otp/verify` → Supabase confirmation + `public.profiles` sync → `/dashboard`.
3. **Remaining Dark Theme & API Shape Bugs in `DashboardPage.jsx` & `SchemesPage.jsx`:**
   - `DashboardPage.jsx` still uses dark `#0D1418`/`#121B20` cards, `user?.district || 'Guntur'` fake default, and `res.documents`/`res.schemes`/`res.applications` instead of FastAPI's `res.items` / `res.total`.
   - `SchemesPage.jsx` still uses dark `#121B20` styling, passes literal `'All'` for `category`/`level` to FastAPI, reads `res.schemes` instead of `res.items`, and lacks StateSelect + Beneficiary + Pagination controls.
4. **Typography System:** Need `DM Serif Display` (editorial headings), `Inter` / `Manrope` (body), and `IBM Plex Mono` (technical labels) with `Noto Sans Devanagari` + `Noto Sans Telugu` fallbacks.
5. **Pending Live DB Migration:** `supabase/migrations/004_v3_platform_tables.sql` (7 V3/V5 tables) must be applied in Supabase SQL Editor.
