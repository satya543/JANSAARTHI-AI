# JANSAARTHI-AI V5.2 — End-to-End Test Report

## 1. Playwright Browser E2E (`tests/e2e/app.spec.mjs`)
Executed against live FastAPI (`http://127.0.0.1:8000`) + hosted Supabase + Jina v3 + Gemini (`gemini-flash-lite-latest`) + Vite (`http://127.0.0.1:5173`):

- **Result:** `3 passed (28.2s)`
  1. `Landing page renders on desktop & mobile without console errors and switches languages` — **PASS** (`2.5s`)
  2. `Unauthenticated access to /dashboard redirects to /login` — **PASS** (`1.4s`)
  3. `Authenticated citizen flows: Eligibility (Woman), AI Assistant (EN/HI/TE + persistence), Schemes, Compare, Checklist, Tracker, Profile` — **PASS** (`21.0s`)

### Real Bugs Caught & Fixed During Playwright E2E
1. **Eligibility Zod enum mismatch:** `UserOut` returned lowercase `'obc'`, failing Zod's `'General' | 'OBC' | 'SC' | 'ST' | 'EWS'` validation in `EligibilityWizardPage.jsx` and `ProfileSettingsPage.jsx`. Fixed with `normalizeCategory()`.
2. **AI Assistant crash on `messages.map()`:** `AssistantPage.jsx` assumed `/chat/history` sessions embedded a `messages` array (`setMessages(res.conversations[0].messages)`), causing `Cannot read properties of undefined (reading 'map')` when reloading or rendering history. Fixed by fetching session messages via `aiService.getHistory(sessionId)` and guarding `messages` in `ChatbotInterface.jsx`.
3. **Citation field mismatch & theme:** `MessageCitations.jsx` read `url`/`snippet` instead of `source_url`/`evidence_snippet` and used old dark theme colors. Updated to read both and styled in Warm Ivory / Deep Forest.

## 2. Live API End-to-End Verification (`task-1081`, `task-1095`)
- `POST /api/v1/auth/login` -> `200 OK`
- `GET /api/v1/schemes/stats` -> `200 OK` (`total_schemes: 10494, source: supabase_live`)
- `GET /api/v1/schemes/?page_size=3` -> `200 OK` (`total: 10494`)
- `GET /api/v1/schemes/compare` -> `200 OK` (`compared: 2`)
- `POST /api/v1/eligibility/assess` -> `200 OK` (`total: 30, eligible: 30`)
- `POST /api/v1/chat/query` (`en`) -> `200 OK`, `provider="ai"`, `citations=5`, `reply_len=309`
- `POST /api/v1/chat/query` (`hi`) -> `200 OK`, `provider="ai"`, `citations=5`, `reply_len=569`
- `POST /api/v1/chat/query` (`te`) -> `200 OK`, `provider="ai"`, `citations=5`, `reply_len=330`
- `GET /api/v1/chat/history` -> `200 OK` (`sessions: 1`)
- `POST /api/v1/checklists/generate` -> `201 Created`
- `POST /api/v1/applications/` -> `201 Created`
- `GET /api/v1/applications/` -> `200 OK` (`total: 1`)
- `GET /api/v1/notifications/` -> `200 OK` (`total: 1`)

## 3. Automated Suites
- **Backend pytest (`backend/tests`):** `101 passed, 1 skipped`
- **AI & Eligibility pytest (`ai-engine/tests tests/ai tests/eligibility`):** `79 passed, 1 skipped`
- **Ruff lint (`backend ai-engine tests`):** `All checks passed!`
