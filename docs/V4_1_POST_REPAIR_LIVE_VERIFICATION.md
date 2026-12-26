# JANSAARTHI-AI V4.1 — Post-Repair Live End-to-End Verification

**Date:** 2026-12-26  
**Branch:** `feature/v4-1-full-platform-recovery`

---

## 1. Live Verification Matrix (Actual Runtime Evidence)

| Component / Check | Endpoint / Probe | HTTP / Result | Status |
|---|---|---|---|
| **Backend Health** | `GET http://127.0.0.1:8000/health` | `200 OK` (`"database":"connected"`, `"database_backend":"supabase"`) | **PASS** |
| **OpenAPI Docs** | `GET http://127.0.0.1:8000/docs` | `200 OK` | **PASS** |
| **Frontend Server** | `GET http://127.0.0.1:5173/` | `200 OK` | **PASS** |
| **Protected Route Guard** | `GET /api/v1/auth/me` & `/api/v1/schemes/` (no token) | `401` (`Authentication credentials were not provided`) | **PASS** |
| **Supabase `schemes`** | REST `schemes?select=id` | `206` (**10,494** live rows) | **PASS** |
| **Supabase `scholarships`** | REST `schemes?name=ilike.*scholarship*` | `206` (**624** live scholarships) | **PASS** |
| **Supabase `scheme_embeddings`** | REST `scheme_embeddings?select=id` | `206` (**10,494** live `halfvec(1024)` vectors) | **PASS** |
| **Supabase `profiles`** | REST `profiles?select=id` | `200` (**1** live row) | **PASS** |
| **Jina AI `jina-embeddings-v3`** | `POST https://api.jina.ai/v1/embeddings` | `200 OK` (**1024** dimensions) | **PASS** |
| **Supabase `match_schemes` RPC** | `POST /rest/v1/rpc/match_schemes` | `200 OK` (3 real PM-KISAN / KVP hits returned) | **PASS** |
| **Live End-to-End RAG (EN)** | `RAGPipeline.answer_question` (`gemini-flash-lite-latest`) | `citations=5`, `tokens=782` (`is_estimated=False`), `ret=1661ms`, `gen=1005ms` | **PASS** |
| **Live End-to-End RAG (HI)** | `RAGPipeline.answer_question` (`gemini-flash-lite-latest`) | `citations=5`, `tokens=833` (`is_estimated=False`), `ret=1397ms`, `gen=2302ms` | **PASS** |
| **Live End-to-End RAG (TE)** | `RAGPipeline.answer_question` (`gemini-flash-lite-latest`) | `citations=5`, `tokens=800` (`is_estimated=False`), `ret=1212ms`, `gen=1024ms` | **PASS** |
| **Gmail SMTP Auth** | `smtp.gmail.com:587` STARTTLS | `GMAIL_SMTP_AUTH: OK` | **PASS** |
| **Grafana Cloud `remote_write`** | Basic Auth probe | `400 snappy: corrupt input` (auth accepted) | **PASS** |
| **Migration `004_v3_platform_tables.sql`** | REST check on 7 V3 tables | `404` (`auth_otps`, `rate_limit_buckets`, `form_extractions`, `ai_usage_logs`, `monitoring_alerts`, `admin_audit_logs`, `user_preferences`) | **BLOCKED (Manual SQL Editor apply required)** |
| **Docker Tesseract OCR** | `docker info` | Daemon not running (`dockerDesktopLinuxEngine` pipe missing) | **BLOCKED** |
| **Playwright Browser E2E** | `find_spec('playwright')` | `False` (Playwright not installed in `.venv`) | **BLOCKED** |

---

## 2. Live RAG Fixes Applied During Verification
1. **`ai-engine/jansaarthi_ai/config.py` & `backend/app/core/config.py`:** Updated default `GEMINI_CHAT_MODEL` from deprecated `gemini-3.5-flash-lite` / `gemini-2.5-flash-lite` (`404`) to active `gemini-flash-lite-latest` and added `gemini-flash-lite-latest` / `gemini-3.1-flash-lite-preview` / `gemini-3-flash-preview` to `gemini_pricing_json`.
2. **`ai-engine/jansaarthi_ai/vector_store.py`:** Fixed `SupabasePgVectorStore.search_schemes()` to map `chunk_text` -> `text`, `scheme_id` -> `parent_id`, and `name` / `official_url` / `level` / `state` / `category` -> `metadata`, and gracefully return `[]` on `404` from `match_document_chunks` when querying general schemes without user documents.

---

## 3. Remaining Manual Blockers
1. **Apply `supabase/migrations/004_v3_platform_tables.sql`** in the Supabase SQL Editor (all 7 V3 tables currently return `404`).
2. **Start Docker Desktop** and run `.\start-ocr.bat` to verify live EN/HI/TE OCR (`tests/ocr/test_ocr_integration.py`).
3. **Install Playwright** (`pip install playwright && playwright install chromium`) for automated browser screenshots and E2E UI verification.
