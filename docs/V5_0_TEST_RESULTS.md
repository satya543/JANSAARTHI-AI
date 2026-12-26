# JANSAARTHI-AI V5.0 — Test Results

| Suite | Command | Passed | Failed | Skipped / Blocked |
|---|---|---:|---:|---:|
| Backend (`backend/tests`) | `.venv\Scripts\python.exe -m pytest backend/tests -q` | 101 | 0 | 1 skipped |
| AI / RAG & Eligibility | `.venv\Scripts\python.exe -m pytest ai-engine/tests tests/ai tests/eligibility -q` | 79 | 0 | 1 skipped |
| Ruff Lint | `.venv\Scripts\python.exe -m ruff check backend ai-engine tests` | All passed | 0 | 0 |
| Frontend ESLint | `cd frontend && npm run lint` | 0 errors | 0 | 3 warnings |
| Frontend Vitest | `cd frontend && npm run test` | 10 | 0 | 0 |
| Frontend Production Build | `cd frontend && npm run build` | Built (`dist/`) | 0 | 0 |
| Live Jina + Supabase `match_schemes` + Gemini (`EN/HI/TE`) | Python live probe | 3 / 3 | 0 | 0 |
| Live Gmail SMTP Auth | `smtp.gmail.com:587` | OK | 0 | 0 |
| Docker OCR (`tests/ocr`) | Docker Desktop daemon not running | 0 | 0 | Blocked |
| Playwright Browser E2E | Playwright not installed in `.venv` | 0 | 0 | Blocked |
