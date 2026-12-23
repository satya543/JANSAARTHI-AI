# TASK.md — JANSAARTHI-AI Master Task Tracker

## Team Coordination Overview
All 4 members work in parallel on dedicated branches and coordinate via `docs/coordination/<ROLL_NUMBER>.md` and `docs/API_CONTRACT.md`.

---

## 1. 24501A0580 — Frontend Architect & Foundation Owner (`feature/frontend`)
**Status:** `Frontend Complete (Mock-Ready for Integration)`

### Responsibilities
- [x] Inspect repository & initialize shared foundation (`AGENTS.md`, `TASK.md`, `README.md`, `.gitignore`, `.env.example`, `docs/`).
- [x] Push initial foundation to `main` and switch to `feature/frontend`.
- [x] Scaffold `frontend/` with React, Vite, Tailwind CSS, React Router, Axios, Lucide React, React Hook Form, Zod, Recharts, React Hot Toast.
- [x] Implement core architecture: AuthContext, LanguageContext (EN/HI/TE), Axios API client, isolated mock service layer, ErrorBoundary.
- [x] Build reusable UI components: Navbar, Sidebar, DashboardCards, FileUploader, PdfPreview, Chatbot, ChatHistory, MessageCitations, EligibilityCards, DocumentChecklist, ProgressTracker, FormField, SchemeComparisonTable, LanguageSelector, Skeleton, EmptyState.
- [x] Implement all 15 pages:
  1. Landing page (`/`)
  2. Login page (`/login`)
  3. Registration page (`/register`)
  4. Citizen dashboard (`/dashboard`)
  5. Government document upload (`/documents/upload`)
  6. AI document chat assistant (`/assistant`)
  7. Scheme discovery (`/schemes`)
  8. Scheme details (`/schemes/:id`)
  9. Eligibility assessment wizard (`/eligibility`)
  10. Personalized document checklist (`/checklist`)
  11. Smart application form assistant (`/apply`)
  12. Application progress tracker (`/tracker`)
  13. Scheme comparison (`/compare`)
  14. User profile & settings (`/profile`)
  15. Document history (`/documents/history`)
- [x] Write & pass ESLint, Vitest + React Testing Library tests, and production build.
- [x] Update `docs/coordination/24501A0580.md` and push `feature/frontend`.

### Dependencies
- Backend APIs from `24501A05B6` (Auth, Documents, Schemes) — mocked in `mockService.js` until live.
- AI endpoints from `24501A0575` (Chat, OCR extraction) — mocked until live.
- Eligibility & Application APIs from `24501A0581` — mocked until live.

---

## 2. 24501A05B6 — Backend Architect & Core API Owner (`feature/backend`)
**Status:** `Pending Foundation`

### Responsibilities
- [ ] Set up `backend/` server, database connection, and environment configuration.
- [ ] Implement Authentication APIs (`/api/auth/register`, `/api/auth/login`, `/api/auth/me`).
- [ ] Implement Document Upload & History APIs (`/api/documents/upload`, `/api/documents`, `/api/documents/:id`).
- [ ] Implement Scheme Discovery & Details APIs (`/api/schemes`, `/api/schemes/:id`, `/api/schemes/compare`).
- [ ] Implement User Profile & Settings APIs (`/api/profile`).
- [ ] Document any schema or endpoint updates in `docs/coordination/24501A05B6.md`.

### Dependencies
- `docs/API_CONTRACT.md` & `docs/DATABASE_SCHEMA.md` (provided in foundation).

---

## 3. 24501A0575 — AI & RAG Engine Owner (`feature/ai-engine`)
**Status:** `Pending Foundation`

### Responsibilities
- [ ] Set up `ai-engine/` Python service with OCR/PDF extraction and RAG pipeline.
- [ ] Implement Document Analysis endpoint (`/api/ai/analyze-document`) returning extracted fields and summary.
- [ ] Implement Multilingual Chat Assistant endpoint (`/api/ai/chat`) supporting English, Hindi, and Telugu with source citations.
- [ ] Implement Chat History persistence/retrieval (`/api/ai/history`).
- [ ] Update `docs/coordination/24501A0575.md` with model/API readiness.

### Dependencies
- `docs/API_CONTRACT.md` & document storage paths from `24501A05B6`.

---

## 4. 24501A0581 — Eligibility, Application & Integration Owner (`feature/eligibility-apps`)
**Status:** `Pending Foundation`

### Responsibilities
- [ ] Implement Eligibility Assessment Engine (`/api/eligibility/evaluate`).
- [ ] Implement Personalized Document Checklist API (`/api/checklist/:schemeId`).
- [ ] Implement Smart Application Form Assistant & Submission APIs (`/api/applications`, `/api/applications/:id`).
- [ ] Implement Application Progress Tracker API (`/api/applications/track`).
- [ ] Lead end-to-end integration tests in `tests/`.
- [ ] Update `docs/coordination/24501A0581.md`.

### Dependencies
- Core backend from `24501A05B6` and AI extraction from `24501A0575`.

---

## Acceptance Criteria (Project-Wide)
1. All services install, build, and start cleanly.
2. Frontend matches `docs/API_CONTRACT.md` without inventing unagreed payloads.
3. All 15 frontend pages are responsive, accessible, and tested.
4. No secrets or PII committed to Git.
5. All coordination logs are up to date.
