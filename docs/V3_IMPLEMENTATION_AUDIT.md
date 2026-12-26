# JANSAARTHI-AI V3 — Complete Repository Implementation Audit

**Audit Date:** 2026-12-26  
**Branch:** `feature/v3-platform-transformation` (branched from `main` @ `ccd4d24`)  
**Auditor:** Principal Architect / Full-Stack Verification

---

## 1. Existing Implemented Functionality

### Frontend (`frontend/`)
- **Stack:** React 19, Vite 6, Tailwind CSS v4, React Router v7, Axios, Lucide React, React Hook Form, Zod, Recharts, Framer Motion (`framer-motion`), Context API (`AuthContext`, `LanguageContext`).
- **Pages (20 files):** `LandingPage`, `HowItWorksPage`, `PublicAssistantPage`, `AboutPage`, `ResourcesPage`, `ContactPage`, `LoginPage`, `RegisterPage`, `ForgotPasswordPage`, `DashboardPage`, `DocumentUploadPage`, `DocumentHistoryPage`, `AssistantPage`, `ChatHistoryPage`, `SchemesPage`, `SchemeDetailsPage`, `EligibilityWizardPage`, `ChecklistPage`, `SmartApplyPage`, `TrackerPage`, `ComparePage`, `ProfileSettingsPage`.
- **Current Visual Theme:** Dark slate/emerald (`#070B0E`, `#10B981`). Public navbar currently exposes 7 links (`Home`, `Schemes`, `How It Works`, `AI Assistant`, `About`, `Resources`, `Contact`).

### Backend (`backend/`)
- **Stack:** Python 3.12, FastAPI, Pydantic v2, Uvicorn, Supabase (`supabase`, `psycopg`), Prometheus (`prometheus-client`).
- **Routers (`/api/v1`):**
  - `auth` (`/register`, `/login`, `/logout`, `/me`)
  - `users` (`/profile`)
  - `documents` (`/upload`, `/`, `/compare`, `/{id}`, `/{id}/download`, `/{id}/process`, `/{id}/status`, `/{id}/versions`, `/{id}/extract`, `/{id}/summarize`, `/{id}/ask`, `/{id}/explain`)
  - `schemes` (`/`, `/compare`, `/{id}/sources`, `/{id}`)
  - `eligibility` (`/evaluate`, `/assessments`)
  - `engine` (Deterministic eligibility engine mounted at `/api/v1/engine`)
  - `applications` (`/`, `/{id}`, `/track`)
  - `chatbot` (`/chat/query`, `/chat/history`, `/chat/sessions/{id}`)
  - `checklists` (`/{scheme_id}`)
  - `notifications` (`/`)
- **Middleware:** `CorrelationIdMiddleware`, `PrometheusMiddleware`, `SecurityHeadersMiddleware`, `CORSMiddleware`, PII-redacting log filter (`redact_pii`).

### AI Engine (`ai-engine/`)
- **Canonical Package:** `ai-engine/jansaarthi_ai/` (FastAPI app, `rag.py`, `embeddings.py`, `llm.py`, `multilingual.py`, `vector_store.py`, `document_intelligence.py`, `form_copilot.py`, `eligibility_intelligence.py`, `scheme_comparison.py`, `consistency.py`, `contradiction.py`, `voice.py`, `security.py`, `ingestion.py`).
- **Legacy Package:** `ai-engine/ai_engine/` (preserved for backward compatibility).
- **Embeddings & Vector Store:** Jina AI `jina-embeddings-v3` (1024-dim `halfvec(1024)`) backed by Supabase `pgvector` HNSW indexes and `match_schemes` / `match_document_chunks` RPCs.
- **LLM:** `LLMRouter` with Gemini (`gemini-2.5-flash-lite` / configurable) as primary, Groq as secondary, and deterministic offline extractive fallback.

### OCR (`docker/`)
- Dockerized Tesseract OCR 5.5.0 (`docker/Dockerfile.ocr`, `docker/ocr-compose.yml`, `docker/ocr_service.py`) with `eng.traineddata`, `hin.traineddata`, `tel.traineddata`.

### Database (`supabase/migrations/`)
- 3 migrations (`001_initial_schema.sql`, `002_grants.sql`, `003_jina_embeddings_v3.sql`) defining 14 core tables with RLS enabled on all tables and `halfvec(1024)` HNSW indexes.
- Live Supabase verification: `schemes` = **10,494** records; `scheme_embeddings` = **10,494** records.

---

## 2. Existing Tested Functionality (Baseline Run)

| Suite | Command | Result |
|---|---|---|
| Backend Unit/Integration | `.venv\Scripts\python.exe -m pytest backend/tests -q` | **94 passed, 1 skipped** (live Supabase test skipped when env not active) |
| Cross-Service AI & Eligibility | `.venv\Scripts\python.exe -m pytest tests/ai tests/eligibility -q` | **62 passed, 1 skipped** |
| AI Engine Tests | `.venv\Scripts\python.exe -m pytest ai-engine/tests -q` | **17 passed** |
| Frontend ESLint | `cd frontend && npm run lint` | **0 errors, 2 warnings** (`react-refresh/only-export-components`) |
| Frontend Vitest | `cd frontend && npm run test` | **9 passed** (1 test file) |
| Ruff Lint | `.venv\Scripts\python.exe -m ruff check backend ai-engine tests` | **1 error** (`BLE001` in `tests/ocr/test_ocr_integration.py:25`) |

---

## 3. Existing Verified Integrations

- **Supabase REST & Auth (`SUPABASE_URL`, `SUPABASE_SECRET_KEY`):** Verified live via HTTPS REST API (`206` with `content-range: 0-0/10494` on `schemes` and `scheme_embeddings`).
- **Grafana Cloud Prometheus Remote-Write (`GRAFANA_PROM_REMOTE_WRITE_URL`, `GRAFANA_PROM_USERNAME`, `GRAFANA_CLOUD_TOKEN`):** Verified live (`Stack /api/health` -> `200`; `remote_write` auth probe -> `400 snappy: corrupt input`, confirming Basic Auth is accepted and endpoint is reachable). Note: `Stack /api/org` with Bearer `GRAFANA_CLOUD_TOKEN` returned `401` (token is a Prometheus/metrics access policy token, not a Grafana UI Org token).
- **Direct PostgreSQL DSN (`DATABASE_URL`):** Host `db.dmnvahgyinxkbvhtkckz.supabase.co` failed IPv4 DNS resolution (`getaddrinfo failed`) on this Windows machine; Supabase REST/PostgREST over HTTPS works reliably.
- **Docker OCR:** Docker Desktop daemon is currently not running on this machine (`npipe:////./pipe/dockerDesktopLinuxEngine` unavailable); OCR container tests are blocked until Docker Desktop is started.

---

## 4. Missing Implementations (Gaps for V3)

1. **Email Authentication with 6-Digit OTP:** No OTP generation, hashing, SMTP delivery (using `EMAIL_NAME` / `EMAIL_PASSWORD`), 5-min expiry, replay protection, or dedicated 6-box OTP verification UI (`/verify-otp`).
2. **Production-Safe Auth Rate Limiting:** `RateLimiter` in `backend/app/core/rate_limit.py` is in-memory only (`dict[str, deque[float]]`) and defaults `auth_rate_limit_requests=20` instead of **5 attempts per 60s** across IP + account/email.
3. **Public Navigation & Complete V3 Design Transformation:** Current frontend uses a dark `#070B0E` theme and exposes 7 public nav links including `/schemes` and `/ai-assistant`. V3 requires Deep Forest (`#173A32`) / Warm Ivory (`#F7F5ED`) / Muted Gold (`#C7A96B`) editorial theme and 4 public nav links (`Home`, `About Us`, `How It Works`, `Contact Details`).
4. **Multilingual Voice Assistant:** `voice.py` exists in `ai-engine`, but there is no dedicated interactive Voice Assistant page/component with Web Speech API (EN/HI/TE), editable transcript, TTS playback, and language persistence.
5. **Advanced RAG Upgrades:** `rag.py` currently uses weighted linear sum (`dense_weight * dense + lexical_weight * lex`) rather than true **Reciprocal Rank Fusion (RRF)** + **Cross-Encoder Reranker** + PostgreSQL full-text search + query rewriting + telemetry metrics (retrieval/rerank/LLM latency & token usage).
6. **Complete Scheme & Scholarship Discovery:** `schemes.py` only filters `search`, `category`, `state` (missing `level`, `beneficiary`, `income`, `age`, `student`/`farmer`/`housing` filters, and dedicated Scholarship Discovery).
7. **Intelligent Form-Filling Assistant:** `form_copilot.py` exists in `ai-engine`, but backend `/api/v1/forms/...` and dedicated frontend Form Assistant workflow (upload form -> OCR -> field mapping from vault -> review -> downloadable draft) are not wired end-to-end.
8. **Scheme Application Checklist & Preparation Tracker:** Needs scheme-verified required document mapping, upload/vault linking, completion %, save/resume in Supabase, and printable/downloadable checklist.
9. **Dedicated Admin Auth (`/admin/login`) & Monitoring Dashboard:** No `/admin/login`, no server-side admin role enforcement (`admin` RBAC + audit logs), no `/api/v1/admin/monitoring/*` endpoints, no Gemini token/cost tracking service, and no Admin Monitoring UI.

---

## 5. Broken / Risky Implementations & Security Issues

1. **In-Memory Rate Limiter:** Resets on worker restart and does not share state across multiple Uvicorn workers; `auth_rate_limit_requests` is 20 instead of 5.
2. **Environment Loading:** `backend/app/core/config.py` specifies `env_file=".env"` which misses `backend/.env` when uvicorn/pytest is launched from repository root.
3. **Ruff Lint Error:** `tests/ocr/test_ocr_integration.py:25` has `BLE001` blind `except Exception`.
4. **Auth Enumeration Risk:** `SupabaseAuthAdapter.sign_up` currently raises `ConflictError("An account with this email already exists")` directly, which can leak email existence if not handled carefully on OTP/resend/reset flows.
5. **Legacy `ai_engine/` Duplication:** Both `ai-engine/ai_engine/` and `ai-engine/jansaarthi_ai/` exist; `jansaarthi_ai` is canonical and `ai_engine` must be preserved until all references are verified.

---

## 6. Database Migration Risks

- **Never** drop or truncate `schemes` or `scheme_embeddings` (10,494 live `halfvec(1024)` Jina v3 vectors).
- All new tables (`auth_otps`, `rate_limits`, `user_preferences`, `form_extractions`, `ai_usage_logs`, `monitoring_alerts`, `admin_audit_logs`) must be additive (`CREATE TABLE IF NOT EXISTS`, `ALTER TABLE ... ADD COLUMN IF NOT EXISTS`) with strict RLS policies and service-role-only access for admin/auth tables.
