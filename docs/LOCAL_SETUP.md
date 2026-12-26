# JANSAARTHI-AI V5.0 — Local Windows Setup Guide

## 1. Prerequisites
- Python 3.12+ with `.venv` created at repository root (`py -3.12 -m venv .venv`)
- Node.js 20+ & npm
- Docker Desktop (for local Tesseract OCR 5.5.0 EN/HI/TE container)
- Configured `backend/.env` and browser-safe `frontend/.env` (see `.env.example` and `frontend/.env.example`)

## 2. One-Command Startup
```powershell
.\start-all.bat
```
This validates environment configuration (without printing secrets), checks Supabase & pending migrations, attempts to start Docker OCR if Docker Desktop is available, launches FastAPI (`http://127.0.0.1:8000`) and Vite (`http://127.0.0.1:5173`), writes logs to `logs/`, and prints the live service status table.

## 3. Stop / Restart / Health Check
- Check status: `powershell -ExecutionPolicy Bypass -File .\check-services.ps1`
- Stop project servers safely: `.\stop-all.bat`
- Restart project servers cleanly: `.\restart-all.bat`
- Start OCR only: `.\start-ocr.bat`
