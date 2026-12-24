# AGENTS.md — JANSAARTHI-AI Engineering & Collaboration Charter

## 1. Project Overview
**JANSAARTHI-AI** is an AI-powered Indian Government Document and Application Assistant. It empowers citizens to:
- Discover central and state government welfare schemes.
- Upload official documents (Aadhaar, PAN, Income Certificate, Caste Certificate, Ration Card, etc.) for AI-assisted parsing and verification.
- Ask questions in **English, Hindi, and Telugu** via an AI document & scheme assistant with source citations.
- Check scheme eligibility through an interactive assessment wizard.
- Generate personalized document checklists and smart pre-filled application forms.
- Track application progress and access official government portals.

---

## 2. Technology Stack
| Layer | Technologies |
| :--- | :--- |
| **Frontend (`frontend/`)** | React 19, Vite, Tailwind CSS, React Router, Axios, Lucide React, React Hook Form, Zod, Recharts, React Hot Toast |
| **Backend (`backend/`)** | Node.js / Express or FastAPI (REST API, Auth/JWT, Document Storage, Scheme & Application CRUD) |
| **AI Engine (`ai-engine/`)** | Python, LLM / RAG Pipeline, OCR / PDF Parsing, Multilingual Embeddings (EN/HI/TE) |
| **Testing (`tests/`, `frontend/`)** | ESLint, Vitest, React Testing Library, Playwright |
| **Monitoring (`monitoring/`)** | Health checks, structured logging, metrics |

---

## 3. Team Members & Module Ownership

| Roll Number | Role | Primary Module(s) | Git Branch |
| :--- | :--- | :--- | :--- |
| **24501A0580** | **Senior Frontend Architect & Foundation Owner** | `frontend/`, `AGENTS.md`, `TASK.md`, `docs/`, root config | `feature/frontend` |
| **24501A05B6** | **Backend Architect & Core API Owner** | `backend/` (Auth, User, Document Upload, Scheme CRUD, History) | `feature/backend` |
| **24501A0575** | **AI & RAG Engine Owner** | `ai-engine/` (Document OCR/Analysis, Scheme Q&A, Citations, Multilingual AI) | `feature/ai-engine` |
| **24501A0581** | **Eligibility, Application & Integration Owner** | `backend/` & `tests/` (Eligibility Engine, Checklists, Smart Forms, Progress Tracker, E2E) | `feature/eligibility-apps` |

> **Strict Module Ownership Rule:**
> No agent or developer may modify another member's module without explicit approval documented in `docs/coordination/<roll_number>.md`. Shared contracts (`docs/API_CONTRACT.md`, `docs/DATABASE_SCHEMA.md`) must be updated via agreed PRs.

---

## 4. Git Branching Rules
- `main`: Protected integration branch. Only `24501A0580` pushes the initial repository foundation to `main`.
- Feature branches:
  - `feature/frontend` (`24501A0580`)
  - `feature/backend` (`24501A05B6`)
  - `feature/ai-engine` (`24501A0575`)
  - `feature/eligibility-apps` (`24501A0581`)
- **Rules:**
  1. Never commit directly to `main` after the initial foundation push.
  2. Never force-push (`git push --force`) to `main` or shared branches.
  3. Always verify build, lint, and tests before committing.
  4. Never commit `.env`, API keys, tokens, or PII.
  5. Use Pull Requests to merge feature branches into `main`.

---

## 5. Communication Protocol
- Every team member maintains a coordination log at `docs/coordination/<ROLL_NUMBER>.md`:
  - `docs/coordination/24501A0580.md`
  - `docs/coordination/24501A05B6.md`
  - `docs/coordination/24501A0575.md`
  - `docs/coordination/24501A0581.md`
- Each log must track:
  - Completed tasks
  - Current implementation status
  - Files created or modified
  - Dependencies & blockers
  - API requirements / contract changes
  - Known issues & next steps
- Read `AGENTS.md`, `TASK.md`, and `docs/API_CONTRACT.md` before every major development phase.

---

## 6. Coding Conventions
- **Frontend:** Functional components with hooks, clear separation of `pages/`, `components/`, `services/`, `context/`, `data/`, and `utils/`. Use Tailwind utility classes with consistent design tokens (Navy `#0F2942`, Teal `#0D9488`, Saffron `#EA580C`).
- **API Integration:** All HTTP calls go through `frontend/src/services/api.js` (Axios instance with interceptors). Mock data must be isolated in `frontend/src/services/mockData.js` and `frontend/src/services/mockService.js` so real endpoints can replace them seamlessly.
- **Validation:** Use `zod` + `react-hook-form` for all user-facing forms.
- **Accessibility:** Semantic HTML, ARIA labels on interactive controls, keyboard navigation, sufficient color contrast.

---

## 7. Security Requirements
- Never hardcode secrets, JWT secrets, or API keys in source files.
- Validate all file uploads (type: PDF/JPG/PNG, max size: 10 MB) on both client and server.
- Store auth tokens securely and clear them on logout or 401 responses.
- Sanitize user inputs and avoid `dangerouslySetInnerHTML`.
- Treat citizen documents (Aadhaar, PAN, Income certificates) as sensitive PII.

---

## 8. Testing Requirements
- **Frontend:** ESLint (`npm run lint`), Vitest + React Testing Library (`npm run test`), production build (`npm run build`), and Playwright E2E where practical.
- Do not mark any task as complete without running and passing relevant tests.
