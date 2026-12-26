# JANSAARTHI-AI — Infrastructure Verification Report

**Branch:** `feature/v6-production-transformation`  
**Verification Date:** 2026-12-26

| Component | Status | Verified Evidence |
| :--- | :--- | :--- |
| **Supabase PostgreSQL Connection (IPv4 Pooler)** | **PASS** | Connected via `aws-1-eu-west-1.pooler.supabase.com:5432` (TLS required) using `scripts/run_migrations.py`. |
| **Migration `004_v3_platform_tables.sql`** | **PASS** | Applied cleanly (`checksum=3363ecf1943d5175`); idempotent re-run reports `Already applied`. |
| **7 New Tables + RLS** | **PASS** | `auth_otps`, `rate_limit_buckets`, `form_extractions`, `ai_usage_logs`, `monitoring_alerts`, `admin_audit_logs`, `user_preferences` — all created with `rls_enabled=True`. |
| **Existing Scheme & Embedding Data** | **PASS** | `schemes=10494` (`1000/1000` sampled `source_name='urbanmorph/schemes'`), `scheme_embeddings=10494` (`jina-embeddings-v3`, `1024`-dim), `scholarships=624`. |
| **Vector Search RPC (`match_schemes`)** | **PASS** | Returned 2 rows with `['scheme_id', 'external_id', 'slug', 'name', 'ministry', 'level', 'state', 'category', 'official_url', 'chunk_text', 'similarity']`. |
| **Docker Desktop & `jansaarthi-ocr`** | **PASS** | `start-docker.ps1` brought Docker daemon ready and `jansaarthi-ocr` running on `http://127.0.0.1:8002` (`tesseract 5.5.0`, languages: `eng`, `hin`, `osd`, `tel`). |
| **Live OCR (`POST /ocr/extract`)** | **PASS** | `eng`: `200 OK` (`772.4ms`), `hin`: `200 OK` (`179.4ms`), `tel`: `200 OK` (`196.6ms`). |
| **Jina Embeddings v3 API** | **PASS** | `200 OK`, returned `1024`-dimensional vector. |
| **Gemini LLM (`gemini-flash-lite-latest`)** | **PASS** | `200 OK`, returned valid generated text. |
| **Gmail SMTP (`smtp.gmail.com:587`)** | **PASS** | TLS + `SMTP_LOGIN: OK` (`gmail.com`). |
| **Grafana Cloud `remote_write` Auth** | **PASS** | Endpoint `prometheus-prod-43-prod-ap-south-1.grafana.net` accepted credentials (empty snappy payload returned `400 corrupt input`, not `401`). |
| **Grafana Cloud Remote PromQL Query** | **BLOCKED** | Returned `401 {"status":"error","error":"authentication error: invalid scope requested"}`. Add `metrics:read` scope to `GRAFANA_CLOUD_TOKEN` (or use a separate read token) to enable remote PromQL verification. |
| **Backend Tests (`pytest backend/tests`)** | **PASS** | `101 passed, 1 skipped` |
| **Ruff Lint** | **PASS** | Verified in CI/local check. |

## Remaining Manual Action
1. In **Grafana Cloud → Access Policies**, grant `metrics:read` scope to your token if you want automated remote PromQL query checks in addition to `remote_write`.
