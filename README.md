# JANSAARTHI-AI — Indian Government Scheme, Document & Application Intelligence Platform

**JANSAARTHI-AI** is a full-stack, multilingual (**English, Hindi, Telugu**) civic-technology platform empowering Indian citizens to discover Central and State welfare schemes, verify official documents in a private vault, assess eligibility deterministically, prepare smart application drafts, and interact via grounded AI and voice assistants—backed by enterprise observability with Prometheus and Grafana Cloud.

---

## 1. Problem Statement & Objectives
Millions of eligible Indian citizens miss out on welfare schemes and scholarships due to fragmented portals, complex circular language, regional language barriers, and uncertainty around required documents. JANSAARTHI-AI solves this by:
- Indexing **10,494** verified government schemes (Urbanmorph repository) with Jina AI `jina-embeddings-v3` (`halfvec(1024)`) + PostgreSQL full-text search.
- Providing deterministic rule-based eligibility evaluation (never fabricated by an LLM).
- Isolating citizen documents in private Supabase Storage with Row Level Security (RLS) and page-level OCR provenance.
- Enforcing password-based Supabase Auth, 5-attempts/60s brute-force rate limiting, and RBAC-protected Admin Monitoring.

---

## 2. Architecture Diagram

```mermaid
flowchart LR
    Citizen["Citizen Browser\n(React 19 + Vite + Tailwind)"] -->|HTTPS REST / JWT| API["FastAPI Backend\n(Python 3.12)"]
    Admin["Admin Console\n(/admin/monitoring)"] -->|Admin RBAC JWT| API
    API -->|Auth, RLS, pgvector\nhalfvec(1024)| Supa["Supabase\n(PostgreSQL + Auth + Storage)"]
    API -->|Hybrid RAG + RRF\n+ Cross-Encoder| AI["AI Engine\n(ai-engine/jansaarthi_ai)"]
    AI -->|1024-dim Query/Doc| Jina["Jina AI\njina-embeddings-v3"]
    AI -->|Grounded Generation\n+ Token Metadata| Gemini["Google Gemini\n(Primary LLM)"]
    API -->|PDF/Image OCR\nEN / HI / TE| OCR["Docker Tesseract OCR 5.5.0\n(:8002)"]
    API -->|/metrics| Prom["Prometheus"]
    Prom -->|remote_write| Grafana["Grafana Cloud"]
```

---

## 3. Technology Stack
| Layer | Technologies |
|---|---|
| **Frontend (`frontend/`)** | React 19, Vite 6, Tailwind CSS v4, React Router v7, Axios, Lucide React, React Hook Form, Zod, Recharts, Framer Motion, Context API |
| **Backend (`backend/`)** | Python 3.12, FastAPI, Pydantic v2, Uvicorn, Supabase Python SDK, Psycopg, Prometheus Client |
| **Database & Storage** | Supabase PostgreSQL, Supabase Auth, Private Supabase Storage, `pgvector` (`halfvec(1024)` + HNSW), Row Level Security |
| **AI & RAG (`ai-engine/`)** | `jansaarthi_ai` canonical engine, Jina AI `jina-embeddings-v3` (1024-dim), Google Gemini (primary), Groq (optional), Hybrid RRF + Cross-Encoder Reranker |
| **OCR (`docker/`)** | Dockerized Tesseract OCR 5.5.0 (`eng`, `hin`, `tel`) |
| **Monitoring (`monitoring/`)** | Prometheus, Grafana Cloud `remote_write`, `/api/v1/admin/monitoring/*` |

---

## 4. Repository Structure
```text
JANSAARTHI-AI/
├── ai-engine/
│   ├── jansaarthi_ai/        # Canonical AI/RAG, Reranker, Multilingual, Form & Document Intelligence
│   ├── ai_engine/            # Legacy package (retained for compatibility)
│   └── tests/                # AI engine unit tests
├── backend/
│   ├── app/
│   │   ├── api/v1/           # auth, admin, schemes, documents, eligibility, forms, checklists, applications, chatbot
│   │   ├── core/             # config, database, deps, rate_limit, monitoring, security
│   │   ├── integrations/     # Supabase Auth, Storage, Gateway, AI client
│   │   ├── middleware/       # Correlation ID, Prometheus, Security Headers, Request Ring Buffer
│   │   └── services/         # otp_service, ai_usage_service, scheme_service, document_service, etc.
│   ├── eligibility/          # Deterministic rule engine (/api/v1/engine)
│   └── tests/                # Backend unit & integration tests
├── docker/                   # Dockerfile.ocr, ocr-compose.yml, tessdata (EN/HI/TE)
├── docs/                     # Architecture, API Contract, DB Schema, V3 Audit/Plan/Testing/Changelog
├── frontend/                 # React 19 + Vite citizen & admin portal
├── monitoring/               # Prometheus & Grafana provisioning configs & alert rules
├── supabase/migrations/      # PostgreSQL + pgvector + RLS migrations (001..004)
├── tests/                    # Cross-service AI, Eligibility, and Docker OCR integration tests
├── start-dev.bat             # Windows local dev launcher (Backend + Frontend)
└── start-ocr.bat             # Windows Docker OCR launcher
```

---

## 5. Setup & Installation (Windows)

### Prerequisites
- Python 3.12+
- Node.js 20+ & npm
- Docker Desktop (for OCR microservice)
- Supabase project, Jina AI key, Gemini API key, Gmail App Password (`EMAIL_NAME`, `EMAIL_PASSWORD`), Grafana Cloud Prometheus credentials

### Environment Variables
Copy `.env.example` to `backend/.env` (never commit `.env` files or secrets):
- **Supabase:** `SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY`, `DATABASE_URL`
- **AI:** `JINA_EMBEDDINGS_API_KEY`, `GEMINI_CHAT_API_KEY`, `GROQ_API_KEY`
- **Password recovery email:** `EMAIL_NAME`, `EMAIL_PASSWORD` (used only for recovery codes; login and registration do not send OTPs)
- **Monitoring:** `GRAFANA_CLOUD_STACK_URL`, `GRAFANA_PROM_REMOTE_WRITE_URL`, `GRAFANA_PROM_USERNAME`, `GRAFANA_CLOUD_TOKEN`

### Database Migrations
Apply SQL migrations in order inside your Supabase SQL Editor:
1. `supabase/migrations/001_initial_schema.sql`
2. `supabase/migrations/002_grants.sql`
3. `supabase/migrations/003_jina_embeddings_v3.sql`
4. `supabase/migrations/004_v3_platform_tables.sql`

### Manual Start Commands
**Frontend:**
```powershell
cd frontend
npm install
npm run dev
```

**Backend:**
```powershell
.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

**Docker OCR (EN / HI / TE):**
```powershell
docker compose -f docker/ocr-compose.yml up -d --build
```

**One-Click Windows Launcher:**
```powershell
.\start-dev.bat
```

---

## 6. Core Features & Architecture Highlights

### Authentication & Rate Limiting
- **Endpoints:** `/api/v1/auth/register`, `/api/v1/auth/login`, `/api/v1/auth/logout`, `/api/v1/auth/me`, `/api/v1/auth/forgot-password`, `/api/v1/auth/reset-password`. Login and registration use email plus password without email OTP; one-time recovery codes remain limited to password reset.
- **Password recovery:** Cryptographically secure 6-digit recovery codes, HMAC-SHA256 hashed at rest, 5-minute TTL, single-use consumption, max 5 verification attempts, 45s resend cooldown, old-code invalidation, and anti-enumeration messaging.
- **Rate Limiting:** **5 attempts per 60 seconds** per-IP and per-account email hash via atomic PostgreSQL RPC (`check_rate_limit`) with HTTP `429` + `Retry-After`.

### Advanced Multilingual RAG (`ai-engine/jansaarthi_ai/`)
- **Pipeline:** Language detection (`en`/`hi`/`te`) -> Query rewriting & English expansion -> Jina v3 `1024-dim` embedding -> Hybrid vector + lexical retrieval -> **Reciprocal Rank Fusion (RRF)** -> **Cross-Encoder Reranking** (`CrossEncoderReranker`) -> Grounded Gemini response with preserved citations & latency/token telemetry.

### Citizen Workspace Features
- **Scheme & Scholarship Discovery (`/schemes`, `/scholarships`):** Filter 10,494+ schemes by Central/State level, beneficiary group, state, education level, and income.
- **Eligibility Wizard (`/eligibility`):** Deterministic rule evaluation separating satisfied, missing, and uncertain conditions.
- **Document Vault (`/documents/upload`, `/documents/history`):** Private Supabase Storage with RLS, Tesseract OCR (EN/HI/TE), and explicit AI access controls.
- **Form-Filling Assistant (`/forms`):** Upload/paste forms -> map fields from verified Document Vault with page provenance -> review/approve -> download draft (never auto-submitted).
- **Multilingual Voice Assistant (`/voice`):** Web Speech API recognition + editable transcript + TTS playback in English, Hindi, and Telugu.
- **Application Checklist & Tracker (`/checklist`, `/apply`, `/tracker`):** Scheme-verified document checklists with save/resume.

### Admin Monitoring & Grafana Cloud (`/admin/login`, `/admin/monitoring`)
- Server-side `admin` RBAC enforcement (`require_admin`) with audit logging (`admin_audit_logs`).
- Prometheus metrics (`jansaarthi_http_requests_total`, `jansaarthi_ai_requests_total`, `jansaarthi_gemini_input_tokens_total`, `jansaarthi_gemini_output_tokens_total`, `jansaarthi_ocr_requests_total`, etc.) with Grafana Cloud `remote_write` support.
- Token & configurable cost analytics, sanitized request logs, service health checks, and alert acknowledgement/resolution.

---

## 7. Testing & Verification
```powershell
# Backend tests
.venv\Scripts\python.exe -m pytest backend/tests -q

# AI, RAG & Eligibility tests
.venv\Scripts\python.exe -m pytest ai-engine/tests tests/ai tests/eligibility -q

# Python lint
.venv\Scripts\python.exe -m ruff check backend ai-engine tests

# Frontend lint, unit tests, and production build
cd frontend
npm run lint
npm run test
npm run build
```

---

## 8. Security & Responsible AI Notice
- Never commit `.env`, API keys, JWT secrets, or citizen PII.
- Uploaded documents are treated strictly as untrusted data inside `<untrusted_document_data>` delimiters.
- JANSAARTHI-AI provides guidance and draft preparation only; it does not auto-submit applications or guarantee government approval.

---

## 9. Contact
- **Support Desk:** `support@jansaarthi.in`
- **Repository:** https://github.com/satya543/JANSAARTHI-AI
