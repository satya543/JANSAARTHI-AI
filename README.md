# JANSAARTHI-AI

**AI-Powered Indian Government Document & Application Assistant**

JANSAARTHI-AI helps Indian citizens discover central and state welfare schemes, upload and verify official documents, ask questions in **English, Hindi, and Telugu**, check eligibility, generate personalized document checklists, and prepare smart application forms with end-to-end progress tracking.

---

## Repository Structure

```
JANSAARTHI-AI/
├── frontend/          # React + Vite + Tailwind CSS citizen portal (24501A0580)
├── backend/           # REST API, auth, document & scheme services (24501A05B6)
├── ai-engine/         # OCR, RAG Q&A, multilingual AI assistant (24501A0575)
├── docs/              # Architecture, API contracts, DB schema & coordination logs
├── tests/             # Cross-service integration & E2E tests (24501A0581)
├── monitoring/        # Health checks and observability configs
├── AGENTS.md          # Team charter, ownership & git rules
├── TASK.md            # Master task tracker & acceptance criteria
└── .env.example       # Environment variable template
```

---

## Quick Start (Frontend)

```bash
cd frontend
npm install
npm run dev
```

### Run Tests & Build
```bash
cd frontend
npm run lint
npm run test
npm run build
```

---

## Team
- **24501A0580** — Frontend Architect & Foundation Owner (`feature/frontend`)
- **24501A05B6** — Backend Architect & Core API Owner (`feature/backend`)
- **24501A0575** — AI & RAG Engine Owner (`feature/ai-engine`)
- **24501A0581** — Eligibility, Application & Integration Owner (`feature/eligibility-apps`)
