# JANSAARTHI-AI — Backend

FastAPI backend for JANSAARTHI-AI: government scheme discovery, eligibility
assessment, private document management, application tracking, chatbot and
document checklists.

- **Laptop ID:** `24501A05B6`
- **Branch:** `feature/backend`
- **Stack:** Python 3.12 (tested on 3.14), FastAPI, MongoDB (`AsyncMongoClient`
  from PyMongo 4.9+), Pydantic v2, PyJWT, pwdlib (Argon2id), HTTPX, pytest.

---

## Quick start

```powershell
cd backend
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt   # runtime + tests
# or: .venv\Scripts\python.exe -m pip install -r requirements.txt # runtime only

# Optional: copy .env.example to .env and edit. Works without .env in dev.
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

- Swagger UI: <http://127.0.0.1:8000/docs>
- ReDoc: <http://127.0.0.1:8000/redoc>
- OpenAPI JSON: <http://127.0.0.1:8000/openapi.json>
- Health: <http://127.0.0.1:8000/health>

MongoDB is expected at `mongodb://127.0.0.1:27017` in development and the
database defaults to `jansaarthi`. The server starts even if MongoDB is down
(Swagger/health stay reachable) and returns **503 `database_unavailable`** for
protected endpoints until MongoDB is reachable. In `APP_ENV=production` the
app refuses to start without an explicit `MONGODB_URI`, a strong
`JWT_SECRET_KEY` (>= 32 chars), non-wildcard CORS and `APP_DEBUG=false`.

On first successful connection the app creates all indexes and seeds the
built-in scheme catalogue when the `schemes` collection is empty.

---

## Project structure

```
backend/
├── app/
│   ├── main.py                 # app factory, lifespan, CORS, exception handlers
│   ├── core/
│   │   ├── config.py           # pydantic-settings configuration
│   │   ├── security.py         # Argon2id hashing + JWT
│   │   ├── database.py         # AsyncMongoClient manager, index specs, get_db
│   │   ├── deps.py             # current user/admin/AI dependencies
│   │   ├── exceptions.py       # AppError hierarchy
│   │   └── rate_limit.py       # in-process sliding-window limiter
│   ├── api/v1/
│   │   ├── auth.py             # /auth/register, /auth/login, /auth/me
│   │   ├── users.py            # /users/me
│   │   ├── documents.py        # upload/CRUD + AI document endpoints
│   │   ├── schemes.py          # list/search/get/compare
│   │   ├── eligibility.py      # assess + history
│   │   ├── applications.py     # CRUD + status workflow + history
│   │   ├── chatbot.py          # /chat/query, /chat/history
│   │   ├── checklists.py       # /checklists/generate, /checklists/{id}
│   │   └── notifications.py    # list/read/read-all/unread-count
│   ├── models/enums.py         # shared domain enums
│   ├── schemas/                # Pydantic v2 request/response contracts
│   ├── repositories/           # MongoDB data access (ObjectId aware)
│   ├── services/               # business logic, AI adapter, seeding
│   └── utils/                  # serialization, validators, file validation
├── tests/                      # pytest + HTTPX suite (86 tests)
├── requirements.txt
├── requirements-dev.txt
├── .env.example
├── pytest.ini
└── README.md
```

Coordination notes live at [`../docs/coordination/24501A05B6.md`](../docs/coordination/24501A05B6.md).

---

## Configuration

All variables can be provided through the environment or `backend/.env`
(see `.env.example`). List variables accept comma-separated values or a JSON
array.

| Variable | Default | Notes |
|---|---|---|
| `APP_ENV` | `development` | `development` / `test` / `production` |
| `APP_DEBUG` | `false` | Must be false in production |
| `MONGODB_URI` | `mongodb://127.0.0.1:27017` | Dev default only; production must set explicitly |
| `MONGODB_DB_NAME` | `jansaarthi` | No spaces or `/\\.$` |
| `AUTO_SEED_SCHEMES` | `true` | Seed catalogue only when collection is empty |
| `JWT_SECRET_KEY` | dev-only default | Production requires >= 32 chars and non-default value |
| `JWT_ALGORITHM` | `HS256` | HS256 / HS384 / HS512 |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | 1..1440 |
| `CORS_ALLOW_ORIGINS` | `http://localhost:3000,http://localhost:5173` | Wildcard forbidden in production |
| `MAX_UPLOAD_SIZE_BYTES` | `10485760` (10 MB) | Enforced while reading the upload |
| `ALLOWED_UPLOAD_CONTENT_TYPES` | PDF, JPEG, PNG, WebP | Magic bytes are verified too |
| `UPLOAD_DIR` | `uploads` | Private storage directory (not served) |
| `AI_SERVICE_BASE_URL` | `http://127.0.0.1:8001` | AI module owned by 24501A0575 |
| `AI_SERVICE_PATH_PREFIX` | `/api/v1` | Prefix for AI module routes |
| `AI_SERVICE_TIMEOUT_SECONDS` | `15` | Connect/read timeout |
| `AI_SERVICE_API_KEY` | empty | Sent as `X-API-Key` when set |
| `AI_SERVICE_ENABLED` | `true` | When false, AI endpoints return 503 `ai_service_disabled` |
| `RATE_LIMIT_ENABLED` | `true` | In-process limiter; use Redis for multiple instances |
| `AUTH_RATE_LIMIT_REQUESTS` / `_WINDOW_SECONDS` | `20` / `60` | Register/login bucket per client IP |
| `DEFAULT_RATE_LIMIT_REQUESTS` / `_WINDOW_SECONDS` | `120` / `60` | Other `/api/v1` routes |

---

## API overview

Base prefix: `/api/v1`. All endpoints except `POST /auth/register` and
`POST /auth/login` require `Authorization: Bearer <access_token>`.

| Method | Path | Description |
|---|---|---|
| POST | `/auth/register` | Register citizen, returns JWT + user |
| POST | `/auth/login` | Login, returns JWT + user |
| GET | `/auth/me` | Current user |
| GET | `/users/me` | Get profile |
| PATCH | `/users/me` | Update profile / eligibility profile fields |
| POST | `/documents/upload` | Upload PDF/image (multipart `file`, `document_type`) |
| GET | `/documents/` | List own documents (`document_type`, `status`, `page`, `page_size`) |
| GET | `/documents/{id}` | Get own document metadata |
| DELETE | `/documents/{id}` | Delete own document metadata + file |
| POST | `/documents/{id}/process` | AI OCR/extraction (optional body `{"language": "en"}`) |
| POST | `/documents/{id}/ask` | Document QA (`{"question", "language"}`) |
| POST | `/documents/{id}/summarize` | Summarize (`{"language", "max_length"?}`) |
| POST | `/documents/{id}/explain` | Multilingual explanation (`{"target_language", "reading_level"}`) |
| POST | `/documents/{id}/extract` | Structured extraction (`{"fields": [...]}`) |
| GET | `/schemes/` | List/search (`search`, `category`, `state`, `page`, `page_size`) |
| GET | `/schemes/compare?ids=a&ids=b` | Compare 2–5 schemes (IDs or slugs, repeat `ids` or comma-separate) |
| GET | `/schemes/{scheme_id}` | Get by ObjectId or slug |
| POST | `/eligibility/assess` | Assess one scheme or all (`{"scheme_id"?, "profile_override"?}`) |
| GET | `/eligibility/history` | Paginated assessments (`scheme_id` filter) |
| POST | `/applications/` | Create application draft |
| GET | `/applications/` | List own applications (`status` filter) |
| GET | `/applications/{id}` | Get own application |
| PATCH | `/applications/{id}` | Update notes/form_data/documents/status |
| GET | `/applications/{id}/history` | Status/change history |
| POST | `/chat/query` | Ask assistant (`message`, `session_id?`, `language`, `scheme_id?`) |
| GET | `/chat/history` | List sessions, or messages with `session_id` |
| POST | `/checklists/generate` | Generate checklist (`scheme_id`, `application_id?`) |
| GET | `/checklists/{id}` | Get own checklist |
| GET | `/notifications/` | List own notifications (`unread_only`) |
| GET | `/notifications/unread-count` | `{"unread": n}` |
| PATCH | `/notifications/{id}/read` | Mark one read |
| POST | `/notifications/read-all` | Mark all read |

### Error format

All errors use a consistent JSON shape:

```json
{ "detail": "Human-readable message", "error_code": "machine_code" }
```

Validation errors (`422`) use a list in `detail` with `loc`/`msg`/`type`
(submitted values such as passwords are never echoed). Common codes:
`validation_error`, `not_authenticated`, `invalid_token`, `token_expired`,
`invalid_credentials`, `not_found` sub-codes, `invalid_object_id`,
`document_not_found`, `file_too_large`, `unsupported_file_type`,
`invalid_file_signature`, `invalid_status_transition`,
`status_transition_forbidden`, `rate_limit_exceeded`,
`database_unavailable`, `ai_service_error`, `ai_service_timeout`,
`ai_service_unavailable`, `ai_invalid_response`, `ai_service_disabled`.

### Example: register, login, profile

```http
POST /api/v1/auth/register
Content-Type: application/json

{
  "email": "citizen@example.com",
  "password": "StrongPass123",
  "full_name": "Test Citizen",
  "phone": "+91 9876543210"
}
```

Response `201`:

```json
{
  "access_token": "<jwt>",
  "token_type": "bearer",
  "expires_in": 3600,
  "user": {
    "id": "66f1c2a1b2c3d4e5f6a7b8c9",
    "email": "citizen@example.com",
    "full_name": "Test Citizen",
    "phone": "+91 9876543210",
    "role": "citizen",
    "date_of_birth": null,
    "gender": null,
    "state": null,
    "district": null,
    "category": null,
    "annual_income": null,
    "occupation": null,
    "is_student": null,
    "is_farmer": null,
    "disability_percentage": null,
    "is_active": true,
    "created_at": "2026-01-01T00:00:00Z",
    "updated_at": "2026-01-01T00:00:00Z"
  }
}
```

```http
PATCH /api/v1/users/me
Authorization: Bearer <jwt>
Content-Type: application/json

{
  "date_of_birth": "1995-05-15",
  "gender": "female",
  "state": "Telangana",
  "category": "obc",
  "annual_income": 150000,
  "occupation": "farmer",
  "is_farmer": true,
  "is_student": false,
  "disability_percentage": 0
}
```

### Example: document upload and AI processing

```http
POST /api/v1/documents/upload
Authorization: Bearer <jwt>
Content-Type: multipart/form-data

file=<aadhaar.pdf>; document_type=aadhaar
```

Response `201` (internal storage path is never returned):

```json
{
  "id": "66f1c2a1b2c3d4e5f6a7b8c9",
  "user_id": "66f1c2a1b2c3d4e5f6a7b8c0",
  "original_filename": "aadhaar.pdf",
  "content_type": "application/pdf",
  "size_bytes": 12345,
  "sha256": "<hex>",
  "document_type": "aadhaar",
  "status": "uploaded",
  "ai_metadata": null,
  "created_at": "2026-01-01T00:00:00Z",
  "updated_at": "2026-01-01T00:00:00Z"
}
```

`POST /api/v1/documents/{id}/process` -> `200`:

```json
{
  "document_id": "66f1c2a1b2c3d4e5f6a7b8c9",
  "status": "processed",
  "ai_metadata": {
    "document_type": "aadhaar",
    "extracted_data": { "name": "Test Citizen", "document_number": "XXXX1234" },
    "summary": "Sample processed document summary",
    "confidence": 0.92,
    "provider": "ai-module"
  }
}
```

On AI failure the document status becomes `failed` and the endpoint returns
`502 ai_service_error` (or `504 ai_service_timeout`).

### Example: eligibility assessment

```http
POST /api/v1/eligibility/assess
Authorization: Bearer <jwt>
Content-Type: application/json

{ "scheme_id": "pm-kisan" }
```

```json
{
  "assessments": [
    {
      "id": "66f1c2a1b2c3d4e5f6a7b8d0",
      "user_id": "66f1c2a1b2c3d4e5f6a7b8c0",
      "scheme_id": "66f1c2a1b2c3d4e5f6a7b900",
      "scheme_slug": "pm-kisan",
      "scheme_name": "Pradhan Mantri Kisan Samman Nidhi (PM-KISAN)",
      "status": "eligible",
      "eligible": true,
      "score": 100.0,
      "matched_criteria": ["Age 30 meets the required range", "..."],
      "unmet_criteria": [],
      "missing_information": [],
      "created_at": "2026-01-01T00:00:00Z"
    }
  ],
  "total": 1,
  "eligible_count": 1
}
```

Status values: `eligible`, `not_eligible`, `needs_more_info`. When
`scheme_id` is omitted all active schemes are assessed. `profile_override`
lets the caller test a hypothetical profile without saving it.

### Example: application workflow

```http
POST /api/v1/applications/
Authorization: Bearer <jwt>
Content-Type: application/json

{
  "scheme_id": "pm-kisan",
  "documents": ["66f1c2a1b2c3d4e5f6a7b8c9"],
  "form_data": {"bank_account": "XXXX1234"},
  "notes": "First application"
}
```

Statuses: `draft`, `submitted`, `under_review`, `documents_required`,
`approved`, `rejected`, `withdrawn`.

Allowed transitions:

| From | To |
|---|---|
| `draft` | `submitted` (citizen/admin), `withdrawn` (citizen/admin) |
| `submitted` | `under_review` (admin), `withdrawn` (citizen/admin) |
| `documents_required` | `submitted` (citizen/admin), `under_review` (admin), `withdrawn` (citizen/admin) |
| `under_review` | `documents_required` / `approved` / `rejected` (admin), `withdrawn` (citizen/admin) |
| `approved` / `rejected` / `withdrawn` | terminal |

Citizens can edit `notes`, `form_data` and `documents` only in `draft` or
`documents_required`. Every status change and edit adds an entry to
`application_history`; status changes create a notification. Invalid
transitions return `409 invalid_status_transition`; valid transitions that
need admin return `403 status_transition_forbidden`. Admin accounts are users
with `role: "admin"` (no public API to self-promote; set in MongoDB).

### Example: chat

```http
POST /api/v1/chat/query
Authorization: Bearer <jwt>
Content-Type: application/json

{ "message": "Tell me about farmer schemes", "language": "en" }
```

Response `200`:

```json
{
  "session_id": "66f1c2a1b2c3d4e5f6a7b8e0",
  "user_message_id": "66f1c2a1b2c3d4e5f6a7b8e1",
  "assistant_message_id": "66f1c2a1b2c3d4e5f6a7b8e2",
  "reply": "AI reply ...",
  "language": "en",
  "provider": "ai",
  "suggestions": ["Check eligibility", "Upload documents"],
  "created_at": "2026-01-01T00:00:00Z"
}
```

If the AI service errors or times out, chat returns `200` with
`provider: "fallback"` and a deterministic catalogue-based reply so citizens
still get guidance. `GET /chat/history` lists sessions; add `session_id` to get
the paginated messages of one session.

### Example: checklist & notifications

```http
POST /api/v1/checklists/generate
Authorization: Bearer <jwt>
Content-Type: application/json

{ "scheme_id": "pm-kisan" }
```

Each scheme `required_documents` entry becomes an item with status `provided`
(matched against the user's latest non-failed document of that
`document_type`), `missing` (required, not uploaded) or `optional` (not
required). `completion_percentage` is required provided / required total.

---

## MongoDB design

Database name: `MONGODB_DB_NAME` (default `jansaarthi`). All `_id` values are
ObjectIds and references (`user_id`, `scheme_id`, `application_id`,
`session_id`, `document_id` in notifications) are stored as ObjectIds and
serialized to 24-char hex strings in API responses.

| Collection | Purpose | Key indexes |
|---|---|---|
| `users` | Accounts + profile/eligibility fields + Argon2id hash | unique `email`; `created_at` |
| `documents` | Private upload metadata | `(user_id, created_at)`, `(user_id, document_type)`, `(user_id, status)` |
| `schemes` | Scheme catalogue (seeded) | unique `slug`; `(is_active, category)`; `state`; text index on name/description/tags |
| `applications` | Application drafts/tracking | `(user_id, created_at)`, `(user_id, status)`, unique `application_number`, `scheme_id` |
| `eligibility_assessments` | Saved eligibility results + profile snapshot | `(user_id, created_at)`, `(user_id, scheme_id)` |
| `chat_sessions` | Conversation metadata | `(user_id, updated_at)` |
| `chat_messages` | Individual messages | `(session_id, created_at)`, `(user_id, created_at)` |
| `document_checklists` | Generated checklists | `(user_id, created_at)`, `(user_id, scheme_id)` |
| `notifications` | User notifications | `(user_id, read, created_at)`, `(user_id, created_at)` |
| `application_history` | Audit trail of application changes | `(application_id, created_at)`, `(user_id, created_at)` |

Indexes are created idempotently in `DatabaseManager.connect()` via
`app/core/database.py::INDEX_SPECS`.

---

## AI module integration contract (owner: 24501A0575)

The backend never implements OCR/RAG. All AI calls go through
`AIServiceProtocol` (`app/services/ai_client.py`); the HTTP implementation
`HttpAIService` calls the AI module at
`{AI_SERVICE_BASE_URL}{AI_SERVICE_PATH_PREFIX}` (default
`http://127.0.0.1:8001/api/v1`). Requests are JSON with header
`X-API-Key: <AI_SERVICE_API_KEY>` when configured. Document content is sent
base64-encoded in `content_base64`.

| Method | Path | Backend request fields | Expected response |
|---|---|---|---|
| POST | `/documents/process` | `document_id, filename, content_type, content_base64, language` | `document_type?, extracted_data? (dict), summary?, confidence? (0..1), provider?` |
| POST | `/documents/qa` | `document_id, filename, content_type, content_base64, question, language` | `answer (required), language?, sources? (list[str]), provider?` |
| POST | `/documents/summarize` | `document_id, filename, content_type, content_base64, language, max_length?` | `summary (required), language?, provider?` |
| POST | `/documents/explain` | `document_id, filename, content_type, content_base64, target_language, reading_level (simple\|detailed)` | `explanation (required), target_language?, provider?` |
| POST | `/documents/extract` | `document_id, filename, content_type, content_base64, fields (list[str])` | `extracted_data? (dict), missing_fields? (list[str]), provider?` |
| POST | `/chat` | `session_id?, message, language, history (list[{role, content}]), context? ({scheme_id?, scheme_name?})` | `reply (required), language?, suggestions? (list[str]), provider?` |

Error handling:

- Timeout (`AI_SERVICE_TIMEOUT_SECONDS`) -> `504 ai_service_timeout`.
- Non-2xx HTTP status -> `502 ai_service_error`.
- Network/connection error -> `502 ai_service_unavailable`.
- Invalid JSON or schema mismatch (e.g. missing `answer`) -> `502 ai_invalid_response`.
- `AI_SERVICE_ENABLED=false` -> `503 ai_service_disabled`.
- Chat failures fall back to a local reply with `provider: "fallback"` instead
  of failing the request.

**Pending confirmation with 24501A0575:** finalize route names/prefix, whether
the AI module prefers multipart uploads instead of base64 JSON, and the exact
response field names. The backend adapter is the single place to change.

---

## Security notes

- Passwords are hashed with Argon2id via `pwdlib`; password hashes are never
  returned in API responses and validation errors never echo input values.
- JWT access tokens (`HS256` by default) include `sub`, `type=access`, `iat`,
  `exp`, `jti`; expired/tampered/wrong-alg tokens return `401`. No refresh
  tokens yet.
- Ownership checks hide other users' resources behind `404`.
- Uploads: content-type allowlist + magic-byte verification, max-size limit,
  server-generated UUID storage names, sanitized display filenames, files
  stored under `UPLOAD_DIR/<user_id>/` (mode `0600` where supported) and never
  exposed via a static route. If DB persistence fails the newly written file
  is removed. Deleting a document removes both metadata and file.
- Uploaded document bytes/contents are only read for AI calls and are not
  logged; logs record error classes/status codes only.
- CORS is restricted to configured origins; wildcard origins are rejected in
  production.
- Rate limiting: sliding-window per client IP with separate stricter bucket
  for register/login, returning `429` with `Retry-After`. In-process only;
  multi-instance deployments should back it with Redis.
- Unhandled errors return a generic `500 internal_error` without stack traces
  or exception text. MongoDB errors return `503`-style safe messages.
- Production configuration validation prevents starting with default secrets,
  default MongoDB URI, debug mode, or wildcard CORS.

---

## Testing

```powershell
cd backend
.venv\Scripts\python.exe -m pytest -q
```

- 86 tests covering auth, profiles, documents (upload/validation/ownership/AI),
  schemes, eligibility, applications workflow, chat (AI + fallback), checklists,
  notifications, repositories, AI HTTP adapter failures/timeouts, security
  (CORS, rate limits, production config, error leakage), health/OpenAPI.
- Tests use an in-memory async MongoDB adapter over `mongomock`
  (`tests/mongomock_async.py`) and a deterministic `FakeAIService`, so no
  external services are required.
- The repository/service code was also smoke-tested against a real local
  MongoDB 8.x instance (index creation, seeding, full flow) during development.

---

## Known limitations / next steps

- Foundation docs (`AGENTS.md`, `TASK.md`, `docs/ARCHITECTURE.md`, etc.) were
  not present when this module was built; only `backend/` and
  `docs/coordination/24501A05B6.md` were added to avoid conflicting with
  Laptop 1's foundation files.
- Scheme data is provided via seed catalogue; no admin CRUD API for schemes.
- No refresh-token rotation, email verification, password reset, or OTP.
- Admin account provisioning is manual (set `role: "admin"` in MongoDB).
- Local filesystem upload storage is single-instance; object storage can
  replace `DocumentService` storage helpers later.
- In-process rate limiter is single-instance.
- Notifications are currently generated for application create/status events;
  an admin/broadcast notification API is not implemented.
- AI contract fields/paths must be confirmed with 24501A0575 (see above).
