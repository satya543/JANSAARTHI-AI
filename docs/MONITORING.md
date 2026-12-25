# Monitoring & Observability Guide (`JANSAARTHI-AI`)

This repository ships ready-to-use **Prometheus instrumentation**, **Prometheus alert rules**, and an importable **Grafana dashboard**. Neither Prometheus nor Grafana is required to run locally during development, and Docker is **not** a mandatory dependency.

## 1. Metrics Exposed at `/metrics`

| Metric Name | Type | Labels | Purpose |
| --- | --- | --- | --- |
| `jansaarthi_api_requests_total` | Counter | `method`, `path`, `status_code` | Total HTTP API requests processed (using route templates to bound cardinality). |
| `jansaarthi_api_request_duration_seconds` | Histogram | `method`, `path` | HTTP API request latency distribution (5 ms to 10 s buckets). |
| `jansaarthi_api_errors_total` | Counter | `method`, `path`, `status_code`, `error_class` | Count of HTTP 4xx/5xx responses and unhandled exceptions. |
| `jansaarthi_ai_processing_duration_seconds` | Histogram | `task_type`, `pipeline` | AI OCR/extraction/summarization duration (50 ms to 60 s buckets). |
| `jansaarthi_document_processing_failures_total` | Counter | `document_type`, `reason` | Failed document ingestion, OCR, or extraction attempts. |
| `jansaarthi_eligibility_assessments_total` | Counter | `scheme_id`, `status` | Deterministic eligibility evaluations grouped by outcome status. |

## 2. Backend Instrumentation Integration

```python
from backend.monitoring import (
    DEFAULT_METRICS,
    PrometheusMiddleware,
    create_metrics_endpoint,
    track_ai_processing,
)

app.add_middleware(PrometheusMiddleware, metrics=DEFAULT_METRICS)
app.include_router(create_metrics_endpoint(metrics=DEFAULT_METRICS))

# In AI extraction service (24501A0575):
with track_ai_processing(task_type="document_extraction", pipeline="ocr_v1"):
    extracted = run_ocr_pipeline(file_bytes)

# On extraction failure:
DEFAULT_METRICS.record_document_failure(document_type="income_certificate", reason="ocr_timeout")
```

## 3. Future Deployment (No Mandatory Docker)

When the team approves a staging/production monitoring stack:

### Option A — Native Binaries / Managed Service
1. Download Prometheus from the official releases page and start with:
   ```bash
   prometheus --config.file=monitoring/prometheus/prometheus.yml
   ```
   Replace `localhost:8000` in `monitoring/prometheus/prometheus.yml` with the deployed FastAPI service address (and restrict `/metrics` to internal network scraping or basic auth).
2. Install Grafana (or use Grafana Cloud), configure the Prometheus datasource pointing to your Prometheus URL, and import `monitoring/grafana/dashboards/jansaarthi_overview.json`.
3. Optionally point Prometheus Alertmanager at team Slack/Email/PagerDuty receivers using `monitoring/prometheus/alert_rules.yml`.

### Option B — Containerized (Later Team Phase)
Once the team introduces Docker/Compose, mount:
- `monitoring/prometheus/prometheus.yml` and `monitoring/prometheus/alert_rules.yml` into Prometheus.
- `monitoring/grafana/provisioning/` and `monitoring/grafana/dashboards/jansaarthi_overview.json` into Grafana.

## 4. Recommended Alerts & Initial Thresholds

| Alert | Severity | Condition | Action |
| --- | --- | --- | --- |
| `JanSaarthiHighApiErrorRate` | critical | 5xx ratio > 5% for 5m | Inspect backend logs and recent deploys. |
| `JanSaarthiHighApiLatencyP95` | warning | API p95 > 1.5 s for 5m | Check MongoDB indexes and slow downstream AI calls. |
| `JanSaarthiSlowAIProcessing` | warning | AI p95 > 15 s for 10m | Check OCR/LLM provider latency and queue depth. |
| `JanSaarthiDocumentFailureSpike` | warning | > 10 doc failures in 15m | Inspect upload quality trends and OCR parser errors. |
| `JanSaarthiBackendDown` | critical | `up == 0` for 2m | Verify backend process health and network routing. |

## 5. Production Security Notes
- Do **not** expose `/metrics` publicly without network ACLs or reverse-proxy authentication.
- Never place PII (`user_id`, Aadhaar, PAN, names, emails) in Prometheus metric labels.
- Store production credentials and webhook secrets exclusively in **GitHub Actions Secrets** / environment secret stores when deployment workflows are approved.
