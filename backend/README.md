# JANSAARTHI-AI — Backend

FastAPI core backend for JANSAARTHI-AI: citizen authentication, profile
management, private document storage & versioning, scheme discovery,
eligibility assessment, application tracking, checklists, notifications, AI
engine orchestration, and Prometheus/Grafana Cloud observability.

- **Laptop ID:** `24501A05B6`
- **Branch:** `feature/backend`
- **Stack:** Python 3.12+ (tested on 3.14), FastAPI, Pydantic v2, Supabase
  Python SDK (PostgreSQL/PostgREST, Auth, private Storage), optional `psycopg`
  transactions, HTTPX, `prometheus-client`, pytest.
- **Migration note:** The earlier MongoDB backend baseline is preserved in git
  history at commit `42e12ca`. Current `feature/backend` has migrated
  `backend/app/` and active tests to Supabase; `backend/app/` has zero MongoDB
  imports. See [`../docs/coordination/24501A05B6.md`](../docs/coordination/24501A05B6.md)
  for remaining live-environment setup items (applying SQL schema to Supabase,
  confirming AI paths, and reconciling API contract casing with frontend).

---

## Quick start

```powershell
cd backend
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env   # add Supabase & optional Grafana/AI settings
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

- Swagger UI: <http://127.0.0.1:8000/docs>
- ReDoc: <http://127.0.0.1:8000/redoc>
- OpenAPI JSON: <http://127.0.0.1:8000/openapi.json>
- Health: <http://127.0.0.1:8000/health>
- Prometheus metrics: <http://127.0.0.1:8000/metrics>

If Supabase is not configured or temporarily unreachable, startup still
succeeds so `/health` (`status: "degraded"`) and `/docs` stay reachable;
protected endpoints return `503 database_unavailable`.

---

## Project structure

```text
backend/
├── app/
│   ├── main.py                           # app factory, lifespan, middleware, /health, /metrics
│   ├── core/
│   │   ├── config.py                     # pydantic-settings + AliasChoices for Supabase env names
│   │   ├── database.py                   # DatabaseManager + get_db dependency
│   │   ├── deps.py                       # current user/admin, storage, auth, AI dependencies
│   │   ├── exceptions.py                 # AppError hierarchy
│   │   ├── monitoring.py                 # Prometheus metrics definitions
│   │   ├── rate_limit.py                 # sliding-window rate limiter
│   │   └── security.py                   # PII-safe log redaction
│   ├── integrations/
│   │   ├── supabase/
│   │   │   ├── client.py                 # SupabaseManager (service/anon/user async clients)
│   │   │   ├── auth.py                   # Supabase Auth + HS*/JWKS JWT verification
│   │   │   ├── gateway.py                # PostgREST table gateway + optional psycopg transactions
│   │   │   ├── storage.py                # Private bucket upload/download/signed URLs/remove
│   │   │   └── reference_schema.sql      # Backend table/RLS/bucket contract (not Laptop 1's migration)
│   │   ├── ai_engine/                    # AI adapter re-export facade
│   │   └── storage/                      # Storage adapter re-export facade
│   ├── middleware/
│   │   ├── correlation.py                # X-Request-ID propagation & contextvar
│   │   └── observability.py              # Prometheus HTTP metrics + security headers
│   ├── api/v1/
│   │   ├── auth.py                       # register, login, logout, me
│   │   ├── users.py                      # GET/PATCH /users/me
│   │   ├── documents.py                  # upload, list, get, download, status, versions, replace, delete, compare + AI ops
│   │   ├── schemes.py                    # list/search, compare, get, sources
│   │   ├── eligibility.py                # assess, history, get by id
│   │   ├── applications.py               # create, list, get, patch workflow, history
│   │   ├── chatbot.py                    # query, history, delete session
│   │   ├── checklists.py                 # generate, get, update item status, export
│   │   └── notifications.py              # list, unread-count, mark read, mark all read
│   ├── models/enums.py
│   ├── schemas/
│   ├── repositories/                     # Table repositories (UUID-validated)
│   ├── services/                         # Business logic, HttpAIService adapter, scheme seeding
│   └── utils/
├── tests/                                # 94 mocked tests + 1 opt-in live Supabase smoke test
├── requirements.txt
├── requirements-dev.txt
├── .env.example
├── pytest.ini
└── README.md
```

Monitoring configs live in [`../monitoring/`](../monitoring/README.md)
(`prometheus.yml`, `alerts.yml`, `grafana-dashboard.json`).

---

## Configuration

See [`.env.example`](.env.example). Never commit `.env` or real tokens.

| Variable | Aliases | Notes |
|---|---|---|
| `APP_ENV` | — | `development` / `test` / `production` |
| `SUPABASE_URL` | `VITE_SUPABASE_URL` | Required in production |
| `SUPABASE_ANON_KEY` | `SUPABASE_PUBLISHABLE_KEY`, `VITE_SUPABASE_PUBLISHABLE_KEY` | Used for Supabase Auth & RLS client |
| `SUPABASE_SERVICE_ROLE_KEY` | `SUPABASE_SECRET_KEY` | Server-side only; never expose to frontend |
| `SUPABASE_JWT_SECRET` | — | >= 32 chars in production (HS* tokens); JWKS also supported |
| `SUPABASE_STORAGE_BUCKET` | — | Default `citizen-documents` (`public: false`) |
| `SUPABASE_DB_CONNECTION_STRING` | `DATABASE_URL` | Optional direct `psycopg` DSN for transactions |
| `MAX_UPLOAD_SIZE_BYTES` | — | Default `10485760` (10 MB) |
| `ALLOWED_UPLOAD_CONTENT_TYPES` | — | Default PDF, JPEG, JPG, PNG |
| `SIGNED_URL_EXPIRY_SECONDS` | — | Default `300` |
| `AI_SERVICE_BASE_URL` | — | AI service owned by `24501A0575` |
| `AI_SERVICE_PATH_PREFIX` | — | Default `/api/ai` |
| `AI_SERVICE_API_KEY` | — | Sent in `AI_SERVICE_API_KEY_HEADER` (`X-API-Key`) |
| `AI_SERVICE_MAX_RETRIES` / `_BACKOFF_SECONDS` | — | Retries on transient `502`/`503`/`504`/transport errors |
| `METRICS_ENABLED` / `METRICS_TOKEN` | — | `/metrics` requires `METRICS_TOKEN` in production |
| `GRAFANA_CLOUD_STACK_URL` | — | Used by monitoring stack |
| `GRAFANA_PROM_REMOTE_WRITE_URL` | — | Prometheus `remote_write` target |
| `GRAFANA_PROM_USERNAME` | — | Grafana Cloud Prometheus instance ID |
| `GRAFANA_CLOUD_TOKEN` | — | Grafana Cloud access policy token (never log/expose) |
| `OTP_EMAIL_PROVIDER` | — | `smtp` (default) or `resend` for HTTPS delivery on Render Free |
| `RESEND_API_KEY` | — | Resend sending-only API key; required when `OTP_EMAIL_PROVIDER=resend` |
| `EMAIL_FROM` | — | Verified sender address, e.g. `JANSAARTHI-AI <no-reply@your-verified-domain>` |
| `SMTP_HOST` / `SMTP_PORT` | — | SMTP endpoint when `OTP_EMAIL_PROVIDER=smtp`; Render Free blocks ports 465 and 587 |

---

## Testing

```powershell
cd backend
# Offline / mocked suite (94 passed, 1 skipped)
.venv\Scripts\python.exe -m pytest -q

# Opt-in live Supabase PostgREST smoke test (requires configured backend/.env)
$env:RUN_LIVE_SUPABASE_TESTS='1'
.venv\Scripts\python.exe -m pytest tests/test_supabase_live.py -v
```

Mocked tests use in-memory Supabase test doubles (`tests/supabase_mock.py`) and
`FakeAIService` / `httpx.MockTransport`. They are reported separately from the
live Supabase smoke test (`tests/test_supabase_live.py`).
