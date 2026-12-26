# JANSAARTHI-AI V5.1 — Test & Live Verification Report

| Suite / Check | Result | Notes |
|---|---|---|
| Backend `pytest backend/tests` | **101 passed, 1 skipped** | Includes OTP, 5/60s rate limiting, admin RBAC, forms, repositories |
| AI / RAG & Eligibility `pytest ai-engine/tests tests/ai tests/eligibility` | **79 passed, 1 skipped** | Includes RRF + CrossEncoderReranker + deterministic eligibility |
| Ruff (`backend ai-engine tests`) | **All checks passed** | 0 errors |
| Frontend ESLint / Vitest / Vite Build | **0 errors**, **10 passed**, **built (`dist/`)** | Includes Woman-hides-gender & 4-link nav tests |
| Live `POST /api/v1/auth/register/initiate` | **202 Accepted** | Real Gmail SMTP delivery verified |
| Live `start-all.ps1` Docker + OCR | **Docker RUNNING, OCR HEALTHY** | Within `start-all.ps1` run; stopped when non-daemon shell exited |
| `tests/ocr/test_ocr_integration.py` | **6 skipped** | Docker daemon not running in standalone non-daemon shell |
| Playwright Browser E2E | **Blocked** | Playwright not installed in `.venv` |
