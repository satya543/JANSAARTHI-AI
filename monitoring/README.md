# JANSAARTHI-AI Observability — Consolidated Prometheus & Grafana Guide

> **Consolidated Layout:**
> - **Local / Docker Stack (Canonical):**
>   - `monitoring/prometheus/prometheus.yml` — Prometheus scrape config (FastAPI `/metrics` & AI service `/metrics`)
>   - `monitoring/prometheus/alert_rules.yml` — Prometheus alerting rules
>   - `monitoring/grafana/provisioning/` — Grafana datasource & dashboard auto-provisioning
>   - `monitoring/grafana/dashboards/jansaarthi_overview.json` — Overview dashboard
> - **Grafana Cloud `remote_write` Stack:**
>   - `monitoring/prometheus.yml` — Template with `remote_write` for Grafana Cloud
>   - `monitoring/alerts.yml` — Cloud-ready alert rules
>   - `monitoring/grafana-dashboard.json` — Importable Grafana Cloud dashboard

## 1. Metrics Exposed by FastAPI (`/metrics`)
The backend exposes Prometheus exposition metrics via `prometheus-client`:

| Metric | Type | Labels | Description |
| :--- | :--- | :--- | :--- |
| `jansaarthi_http_requests_total` | Counter | `method`, `route`, `status` | Total HTTP requests |
| `jansaarthi_http_request_duration_seconds` | Histogram | `method`, `route` | API latency distribution |
| `jansaarthi_http_errors_total` | Counter | `method`, `route`, `status` | HTTP 4xx/5xx error counts |
| `jansaarthi_document_processing_duration_seconds` | Histogram | `operation` | Document processing latency |
| `jansaarthi_ocr_failures_total` | Counter | `reason` | OCR/processing failures |
| `jansaarthi_upload_failures_total` | Counter | `reason` | Upload validation & storage failures |
| `jansaarthi_ai_service_request_duration_seconds` | Histogram | `operation` | AI engine call latency |
| `jansaarthi_ai_service_failures_total` | Counter | `operation`, `reason` | AI engine errors/timeouts |
| `jansaarthi_eligibility_assessments_total` | Counter | `status` | Eligibility outcomes |
| `jansaarthi_supabase_operation_duration_seconds` | Histogram | `operation`, `table` | Supabase PostgREST latency |
| `jansaarthi_supabase_errors_total` | Counter | `operation`, `table` | Supabase PostgREST errors |
| `jansaarthi_service_up` | Gauge | — | Backend availability |
| `jansaarthi_database_up` | Gauge | — | Supabase availability |
| `jansaarthi_ai_service_up` | Gauge | — | Last AI engine call status |

In production, `/metrics` is protected by `METRICS_TOKEN` (`Authorization: Bearer <token>` or `X-Metrics-Token: <token>`).

## 2. Environment Variables
Set these **only** on the backend host / Prometheus collector (never in `frontend/` or Git):

```env
GRAFANA_CLOUD_STACK_URL=https://<stack>.grafana.net
GRAFANA_PROM_REMOTE_WRITE_URL=https://prometheus-prod-XX.grafana.net/api/prom/push
GRAFANA_PROM_USERNAME=<instance-id>
GRAFANA_CLOUD_TOKEN=<access-policy-token>
METRICS_TOKEN=<strong-random-scrape-token>
```

## 3. Running a Local Prometheus Collector with `remote_write`
1. Render `monitoring/prometheus.yml` with your environment variables (never commit the rendered file):
   ```powershell
   # Using envsubst (Git Bash / WSL) or a template injector into a temp file
   envsubst < monitoring/prometheus.yml > /tmp/prometheus.rendered.yml
   prometheus --config.file=/tmp/prometheus.rendered.yml
   ```
2. Or run Grafana Alloy / Prometheus in Docker with the backend reachable at `host.docker.internal:8000`.
3. Import `monitoring/grafana-dashboard.json` into Grafana Cloud (**Dashboards -> Import**).
4. Load `monitoring/alerts.yml` as alert rules in Prometheus or translate them into Grafana Cloud Alerting.

## 4. Security Rules
- Never expose `GRAFANA_CLOUD_TOKEN` in frontend code, API responses, or logs.
- Never log raw citizen PII (Aadhaar, PAN, emails, phones) in metric labels or logs.
- Use route templates (`/api/v1/documents/{document_id}`), not raw IDs, in the `route` label to prevent cardinality explosions and PII leakage.

## Local Grafana dashboard

1. Add a strong local-only GRAFANA_ADMIN_PASSWORD value to the root .env file.
2. From the repository root run: docker compose -f docker-compose.monitoring.yml up --build -d
3. Open Grafana at http://localhost:3000 and sign in with username admin and the password you set.
4. The provisioned JANSAARTHI-AI Local Operations dashboard uses Prometheus at http://localhost:9090.

Both UIs bind to localhost only. This stack runs the backend from the local checkout and scrapes that local backend. It does not monitor the Render deployment. AI/RAG request volume and latency are shown; answer quality is not automatically measured. Gemini cost is an estimate using the configured model pricing table.
