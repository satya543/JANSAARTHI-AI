"""Tests for Prometheus instrumentation and monitoring config files."""

from __future__ import annotations

import json
from pathlib import Path

import yaml
from prometheus_client import generate_latest

from backend.monitoring.metrics import track_ai_processing

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_metrics_collectors_record_all_six_core_metrics(isolated_metrics):
    isolated_metrics.record_api_request("POST", "/api/v1/eligibility/assess", 200, 0.042)
    isolated_metrics.record_api_request("POST", "/api/v1/eligibility/assess", 403, 0.011)
    isolated_metrics.record_document_failure("income_certificate", "ocr_timeout")
    isolated_metrics.record_eligibility_assessment("pm-kisan", "eligible")

    with track_ai_processing("document_extraction", pipeline="ocr_v1", metrics=isolated_metrics):
        _ = sum(range(100))

    exposition = generate_latest(isolated_metrics.registry).decode("utf-8")
    assert 'jansaarthi_api_requests_total{method="POST",path="/api/v1/eligibility/assess",status_code="200"} 1.0' in exposition
    assert "jansaarthi_api_request_duration_seconds_count" in exposition
    assert 'jansaarthi_api_errors_total{error_class="client_error",method="POST",path="/api/v1/eligibility/assess",status_code="403"} 1.0' in exposition
    assert 'jansaarthi_ai_processing_duration_seconds_count{pipeline="ocr_v1",task_type="document_extraction"} 1.0' in exposition
    assert 'jansaarthi_document_processing_failures_total{document_type="income_certificate",reason="ocr_timeout"} 1.0' in exposition
    assert 'jansaarthi_eligibility_assessments_total{scheme_id="pm-kisan",status="eligible"} 1.0' in exposition


def test_prometheus_and_grafana_configs_are_valid():
    prom_path = REPO_ROOT / "monitoring" / "prometheus" / "prometheus.yml"
    alerts_path = REPO_ROOT / "monitoring" / "prometheus" / "alert_rules.yml"
    dash_path = REPO_ROOT / "monitoring" / "grafana" / "dashboards" / "jansaarthi_overview.json"

    assert prom_path.exists()
    prom_cfg = yaml.safe_load(prom_path.read_text(encoding="utf-8"))
    assert "scrape_configs" in prom_cfg

    assert alerts_path.exists()
    alerts_cfg = yaml.safe_load(alerts_path.read_text(encoding="utf-8"))
    assert len(alerts_cfg["groups"][0]["rules"]) >= 4

    assert dash_path.exists()
    dash_cfg = json.loads(dash_path.read_text(encoding="utf-8"))
    assert dash_cfg["title"] == "JANSAARTHI-AI Service Overview"
    assert len(dash_cfg["panels"]) >= 6
