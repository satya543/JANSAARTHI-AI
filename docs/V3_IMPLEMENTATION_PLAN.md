# JANSAARTHI-AI V3 — Implementation Plan

**Branch:** `feature/v3-platform-transformation`  
**Base Commit:** `ccd4d24`

---

## Phase 1: Audit, Planning & Configuration Hardening
1. Create `docs/V3_IMPLEMENTATION_AUDIT.md`, `docs/V3_IMPLEMENTATION_PLAN.md`, `docs/V3_TESTING_PLAN.md`, `docs/V3_CHANGELOG.md`.
2. Fix `backend/app/core/config.py` to load both `.env` and `backend/.env` seamlessly, and add SMTP (`EMAIL_NAME`, `EMAIL_PASSWORD`), OTP, rate-limit (5 req / 60s), and Gemini pricing config fields.
3. Fix Ruff `BLE001` in `tests/ocr/test_ocr_integration.py`.

## Phase 2: Database Migrations (Additive & Reversible)
Create `supabase/migrations/004_v3_platform_tables.sql`:
- `public.auth_otps`: hashed 6-digit OTPs, purpose (`register`, `login`, `reset`), expiry (5 min), attempts, invalidated flag, IP/UA metadata.
- `public.rate_limit_buckets` + atomic PostgreSQL RPC `check_rate_limit(p_key, p_max_requests, p_window_seconds)` for multi-worker-safe sliding/fixed window throttling.
- `public.user_preferences`: saved discovery filters & language/consent preferences.
- `public.form_extractions`: form assistant drafts, mapped fields, source document/page references, approval state.
- `public.ai_usage_logs`: model, input/output/total tokens, latency, category, estimated cost, actual vs estimated flag (no PII/prompts).
- `public.monitoring_alerts`: alert type, severity, status (`open`, `acknowledged`, `resolved`), metadata.
- `public.admin_audit_logs`: admin actor, action, target, IP, timestamp.
- Full-text search `tsvector` GIN index on `public.schemes` + `hybrid_search_schemes` RPC.
- RLS policies: strict owner-only on citizen tables; `service_role` only on `auth_otps`, `rate_limit_buckets`, `ai_usage_logs`, `monitoring_alerts`, `admin_audit_logs`.

## Phase 3: Security, Email OTP & Rate Limiting (Backend)
1. **Email OTP Service (`backend/app/services/otp_service.py`):**
   - Cryptographically secure 6-digit numeric OTP (`secrets.randbelow`).
   - SHA-256 HMAC hash storage (never plaintext OTP in DB or API responses).
   - 5-minute TTL, single-use, max 5 verification attempts, 60s resend cooldown, invalidates prior OTPs on resend.
   - Branded HTML + plain-text JANSAARTHI-AI email sent via Gmail SMTP (`EMAIL_NAME`, `EMAIL_PASSWORD`) with fallback/mock-safe interface for tests.
   - Anti-enumeration responses on register/resend/forgot-password.
   - Endpoints: `/api/v1/auth/otp/send`, `/api/v1/auth/otp/verify`, `/api/v1/auth/otp/resend`, `/api/v1/auth/forgot-password`, `/api/v1/auth/reset-password`, plus OTP-gated login/register flow.
2. **Production-Safe Rate Limiter (`backend/app/core/rate_limit.py`):**
   - 5 attempts per 60 seconds on `/auth/register`, `/auth/login`, `/auth/otp/*`, `/auth/forgot-password`, `/auth/reset-password`, `/admin/auth/login`.
   - Dual-key throttling: per-IP + per-account/email (`auth:ip:<ip>` and `auth:acct:<sha256(email)>`) to resist rotating IPs.
   - Atomic Supabase/PostgreSQL-backed limiter with clean local fallback for unit tests, returning HTTP `429` + `Retry-After` header.
3. **Admin RBAC (`backend/app/api/v1/admin.py`):**
   - `/api/v1/admin/auth/login` (verifies Supabase Auth + server-side `role == 'admin'` in `profiles` / `app_metadata`).
   - `RequireAdmin` dependency rejecting citizens with `403 Forbidden`.
   - Audit logging on all admin actions.

## Phase 4: Advanced Multilingual RAG, Voice & AI Usage Tracking
1. **Cross-Encoder Reranker & RRF (`ai-engine/jansaarthi_ai/rag.py`):**
   - Genuine cross-encoder scorer (`CrossEncoderReranker` supporting `BAAI/bge-reranker-base` / `ms-marco` when available, plus deterministic semantic/lexical cross-attention fallback when offline) combined with **Reciprocal Rank Fusion (RRF)** (`1 / (k + rank)`).
   - Query rewriting & multi-query expansion for poorly structured citizen queries.
   - Metadata-aware filtering (`level`, `state`, `category`, `beneficiary`).
   - Confidence & evidence metadata (`retrieved_count`, `rerank_scores`, `grounding_status`, `latency_ms`).
2. **Gemini Token & Cost Instrumentation (`backend/app/services/ai_usage_service.py` + `ai-engine/jansaarthi_ai/llm.py`):**
   - Capture `usage_metadata` (`prompt_token_count`, `candidates_token_count`, `total_token_count`) from Gemini responses, clearly marking `is_estimated=False` vs `True`.
   - Configurable model pricing table in `backend/app/core/config.py` / JSON config.
   - Emit Prometheus metrics: `jansaarthi_ai_requests_total`, `jansaarthi_gemini_input_tokens_total`, `jansaarthi_gemini_output_tokens_total`, `jansaarthi_ai_request_failures_total`.

## Phase 5: Backend Domain Extensions
1. **Scheme & Scholarship Discovery (`/api/v1/schemes`):** Extended filters (`level`, `state`, `category`, `beneficiary`, `max_income`, `age`, `scholarship_type`, `education_level`, `farmer_type`, `housing_type`), full-text + faceted search, personalized recommendations.
2. **Form Assistant (`/api/v1/forms`):** Upload form -> OCR -> field extraction -> map from Document Vault -> review & approve -> download structured JSON/PDF/text draft.
3. **Application Checklist & Preparation (`/api/v1/applications` & `/api/v1/checklists`):** Verified required document checklist per scheme, vault linking, completion %, save/resume.
4. **Admin Monitoring (`/api/v1/admin/monitoring/*`):** `/overview`, `/metrics`, `/requests`, `/tokens`, `/costs`, `/services`, `/alerts` (acknowledge/resolve), `/health`, and Grafana Cloud remote-write verification.

## Phase 6: Complete Frontend V3 Redesign & New Citizen/Admin Workflows
1. **Design System:** Deep Forest (`#173A32`), Forest Green (`#245B4A`), Emerald (`#3A8B6F`), Pale Sage (`#DCE8D8`), Warm Ivory (`#F7F5ED`), Soft Stone (`#EAE8DF`), Charcoal (`#202B28`), Muted Gold (`#C7A96B`); typography (`Plus Jakarta Sans` + `Instrument Serif`); Framer Motion transitions with `prefers-reduced-motion` support.
2. **Public Website Redesign:** Minimal 4-link navbar (`Home`, `About Us`, `How It Works`, `Contact Details`); 11-section editorial landing page with custom SVG civic illustrations (no generic robots, no fake government seals).
3. **Auth & OTP UI:** Dedicated 6-digit OTP verification page (`/verify-otp`) with auto-focus, paste support, countdown timer, resend cooldown, loading & success animations.
4. **Citizen Features:**
   - Redesigned Dashboard, Scheme Discovery (with all beneficiary/student/farmer/housing filters), Dedicated Scholarship Discovery (`/scholarships`), Scheme Details, Eligibility Wizard, Document Vault, AI Assistant, Multilingual Voice Assistant (`/voice`), Form-Filling Assistant (`/forms`), Scheme Application Preparation & Checklist (`/apply`, `/checklist`), Comparison, Profile.
5. **Admin Portal:** `/admin/login` and `/admin/monitoring` with sidebar, time-range filters, auto-refresh, Gemini token/cost charts, API endpoint metrics, request logs, service health cards, and alert management.

## Phase 7: Verification, Cleanup, README & Git
1. Run all unit, integration, lint, build, security, and Playwright browser tests.
2. Verify Grafana Cloud remote-write with controlled synthetic metric.
3. Create comprehensive root `README.md`, `start-dev.bat`, `start-ocr.bat`.
4. Clean up unused artifacts, verify `.gitignore` and secret scan, commit incrementally, push branch, and open PR.
