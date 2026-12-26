# JANSAARTHI-AI — Infrastructure Setup Guide

## 1. One-Command Development Startup
Run from the repository root (`C:\Users\J SATYA\JANSAARTHI-AI`):
```powershell
.\start-all.bat
```
Other commands:
- **Check live health:** `.\check-services.bat` (or `.\check-services.ps1`)
- **Stop local services:** `.\stop-all.bat`
- **Restart local services:** `.\restart-all.bat`
- **Docker/OCR only:** `.\start-docker.ps1` / `.\start-ocr.bat` / `.\stop-docker.ps1` / `.\check-docker.ps1`

## 2. Database Verification & Migrations (Supabase Cloud)
Supabase Cloud is a hosted service and is not started locally via Docker.
```powershell
# Verify connectivity, core tables, provenance, counts, and vector RPC
.venv\Scripts\python.exe scripts\verify_db.py

# Check or apply pending additive migrations safely (uses IPv4 pooler fallback)
.venv\Scripts\python.exe scripts\run_migrations.py --dry-run
.venv\Scripts\python.exe scripts\run_migrations.py
```

If direct PostgreSQL (`db.<ref>.supabase.co`) is IPv6-only on your network and pooler credentials differ, copy the **Session Pooler URI** from **Supabase Dashboard → Connect** into `DATABASE_URL` in `backend/.env`, or run `supabase/migrations/004_v3_platform_tables.sql` in **Supabase Dashboard → SQL Editor**.

## 3. Environment Variables (Names Only — Never Commit `.env`)
Required in `backend/.env`:
- `SUPABASE_URL`, `SUPABASE_SECRET_KEY`, `DATABASE_URL`
- `GEMINI_CHAT_API_KEY`, `JINA_EMBEDDINGS_API_KEY`
- `EMAIL_NAME`, `EMAIL_PASSWORD` (Gmail App Password)
- `GRAFANA_CLOUD_STACK_URL`, `GRAFANA_PROM_REMOTE_WRITE_URL`, `GRAFANA_PROM_USERNAME`, `GRAFANA_CLOUD_TOKEN`

Required in `frontend/.env`:
- `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY`
- `VITE_API_BASE_URL` (`http://127.0.0.1:8000/api/v1`)
- `VITE_USE_MOCK_API` (`false`)

## 4. Dockerized Tesseract OCR 5.5.0
```powershell
.\start-docker.ps1
# Health endpoint: http://127.0.0.1:8002/health
```
Supports English (`eng`), Hindi (`hin`), and Telugu (`tel`).

## 5. Prometheus & Grafana Cloud
- Prometheus scrape config: `monitoring/prometheus.yml`
- Alert rules: `monitoring/alerts.yml`
- Dashboard JSON: `grafana/jansaarthi-dashboard.json` (and `monitoring/grafana-dashboard.json`)
- Note: For remote PromQL queries against Grafana Cloud, ensure your token includes `metrics:read` in addition to `metrics:write`.
