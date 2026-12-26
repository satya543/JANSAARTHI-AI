# JANSAARTHI-AI V3 — Comprehensive Testing Plan

## 1. Test Categories & Commands

| Category | Tooling | Scope |
|---|---|---|
| Backend Unit & Integration | `pytest backend/tests` | Auth, OTP, Rate Limiting (4th/5th/6th attempts, multi-IP, multi-worker), Schemes, Eligibility, Documents, Forms, Checklists, Admin Monitoring |
| AI / RAG / Voice | `pytest ai-engine/tests tests/ai` | Hybrid retrieval, RRF, Cross-Encoder Reranking, EN/HI/TE translation & citation preservation, Token usage tracking |
| Eligibility & Contracts | `pytest tests/eligibility` | Deterministic rules, API contract alignment |
| OCR Docker Integration | `pytest tests/ocr` | EN/HI/TE OCR via Docker container (requires Docker Desktop running) |
| Frontend Unit & Component | `cd frontend && npm run test` | Vitest + React Testing Library for Auth, OTP UI, Schemes, Scholarships, Eligibility, Voice, Forms, Checklist, Admin |
| Frontend Lint & Build | `cd frontend && npm run lint && npm run build` | ESLint 0 errors, Vite production bundle |
| Python Lint | `ruff check backend ai-engine tests` | Zero lint violations |
| Browser E2E | Playwright (if installed) | Desktop & mobile layouts, screenshot capture across all 13 key routes |
| Live Integrations | Python probe scripts | Supabase REST (10,494 schemes), Gmail SMTP (non-secret check), Grafana Cloud `remote_write` |

## 2. Specific Security & Rate-Limiting Test Matrix
- **OTP Security:** 6-digit numeric format, 5-min expiry rejection, single-use replay rejection, max attempts lockout, old OTP invalidation on resend, no OTP in API response, no email enumeration.
- **Rate Limiting:** 4th attempt allowed, 5th attempt allowed, 6th attempt rejected (`429` + `Retry-After`), window expiry recovery, multi-IP isolation, multi-worker shared state, account-level throttling across rotating IPs.
- **Admin RBAC:** Citizen JWT rejected with `403` on `/api/v1/admin/*`; unauthenticated rejected with `401`.
- **Log Redaction:** Verify no passwords, OTPs, tokens, Aadhaar, PAN, or API keys appear in logs or `/api/v1/admin/monitoring/requests`.
