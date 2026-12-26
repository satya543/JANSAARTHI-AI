param([switch]$Quiet)

$ErrorActionPreference = "SilentlyContinue"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$PyExe = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $PyExe)) { $PyExe = "python" }

$probeCode = @'
import json, os, socket, httpx
from dotenv import dotenv_values

env = {}
for p in [".env", "backend/.env"]:
    if os.path.exists(p):
        env.update({k: v for k, v in dotenv_values(p).items() if v})

status = {
    "BACKEND": "FAILED",
    "FRONTEND": "FAILED",
    "SUPABASE": "DISCONNECTED",
    "DATABASE": "DISCONNECTED",
    "GEMINI": "CONFIGURED" if env.get("GEMINI_CHAT_API_KEY") else "UNAVAILABLE",
    "JINA": "CONFIGURED" if (env.get("JINA_EMBEDDINGS_API_KEY") or env.get("JINA_API_KEY")) else "UNAVAILABLE",
    "DOCKER": "STOPPED",
    "OCR": "UNAVAILABLE",
    "GMAIL_SMTP": "CONFIGURED" if (env.get("EMAIL_NAME") and env.get("EMAIL_PASSWORD")) else "UNAVAILABLE",
    "GRAFANA": "CONFIGURED" if (env.get("GRAFANA_PROM_REMOTE_WRITE_URL") and env.get("GRAFANA_CLOUD_TOKEN")) else "UNAVAILABLE",
    "MISSING_MIGRATION_004": [],
}

try:
    r = httpx.get("http://127.0.0.1:8000/health", timeout=3)
    if r.status_code == 200:
        status["BACKEND"] = "RUNNING"
        data = r.json()
        if data.get("database") == "connected":
            status["DATABASE"] = "CONNECTED"
except Exception:
    pass

try:
    r = httpx.get("http://127.0.0.1:5173/", timeout=3)
    if r.status_code == 200:
        status["FRONTEND"] = "RUNNING"
except Exception:
    pass

supa_url = (env.get("SUPABASE_URL") or "").rstrip("/")
supa_key = env.get("SUPABASE_SECRET_KEY") or env.get("SUPABASE_SERVICE_ROLE_KEY") or ""
if supa_url and supa_key:
    try:
        h = {"apikey": supa_key, "Authorization": f"Bearer {supa_key}"}
        rs = httpx.get(f"{supa_url}/rest/v1/schemes?select=id&limit=1", headers=h, timeout=5)
        if rs.status_code in (200, 206):
            status["SUPABASE"] = "CONNECTED"
            status["DATABASE"] = "CONNECTED"
        for tbl in ["auth_otps", "rate_limit_buckets", "form_extractions", "ai_usage_logs", "monitoring_alerts", "admin_audit_logs", "user_preferences"]:
            rt = httpx.get(f"{supa_url}/rest/v1/{tbl}?select=id&limit=1", headers=h, timeout=4)
            if rt.status_code == 404:
                status["MISSING_MIGRATION_004"].append(tbl)
    except Exception:
        pass

try:
    ro = httpx.get("http://127.0.0.1:8002/health", timeout=2)
    if ro.status_code == 200:
        status["OCR"] = "HEALTHY"
except Exception:
    pass

print(json.dumps(status))
'@

$raw = $probeCode | & $PyExe - 2>$null
if (-not $raw) {
    Write-Host "[ERROR] Unable to execute service probe with $PyExe" -ForegroundColor Red
    exit 1
}

$info = $raw | ConvertFrom-Json
docker info --format "{{.ServerVersion}}" *> $null
if ($LASTEXITCODE -eq 0) { $info.DOCKER = "RUNNING" }

if (-not $Quiet) {
    Write-Host ""
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host "  JANSAARTHI-AI V5.0 - LIVE SERVICE STATUS" -ForegroundColor Cyan
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host ("  BACKEND    : {0}  (http://127.0.0.1:8000)" -f $info.BACKEND)
    Write-Host ("  FRONTEND   : {0}  (http://127.0.0.1:5173)" -f $info.FRONTEND)
    Write-Host ("  SUPABASE   : {0}" -f $info.SUPABASE)
    Write-Host ("  DATABASE   : {0}" -f $info.DATABASE)
    Write-Host ("  GEMINI     : {0}" -f $info.GEMINI)
    Write-Host ("  JINA       : {0}" -f $info.JINA)
    Write-Host ("  DOCKER     : {0}" -f $info.DOCKER)
    Write-Host ("  OCR        : {0}  (http://127.0.0.1:8002)" -f $info.OCR)
    Write-Host ("  GMAIL SMTP : {0}" -f $info.GMAIL_SMTP)
    Write-Host ("  GRAFANA    : {0}" -f $info.GRAFANA)
    if ($info.MISSING_MIGRATION_004.Count -gt 0) {
        Write-Host ("  [WARN] Pending 004 migration tables: {0}" -f ($info.MISSING_MIGRATION_004 -join ", ")) -ForegroundColor Yellow
        Write-Host "         Apply supabase/migrations/004_v3_platform_tables.sql in Supabase SQL Editor." -ForegroundColor Yellow
    }
    Write-Host "============================================================" -ForegroundColor Cyan
}
