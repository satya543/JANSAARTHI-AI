param([ValidateSet("CLOUD", "LOCAL")][string]$SupabaseMode = "CLOUD")

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

$LogsDir = Join-Path $Root "logs"
if (-not (Test-Path $LogsDir)) { New-Item -ItemType Directory -Path $LogsDir | Out-Null }
$PidFile = Join-Path $LogsDir "dev-pids.json"

Write-Host "[1/7] Validating Python, Node.js, npm, and Supabase mode ($SupabaseMode)..." -ForegroundColor Cyan
$PyExe = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $PyExe)) {
    throw "Canonical .venv not found at $PyExe. Create it with: py -3.12 -m venv .venv"
}
& node --version | Out-Null
& npm --version | Out-Null

if ($SupabaseMode -eq "LOCAL") {
    $supaCli = Get-Command supabase -ErrorAction SilentlyContinue
    if (-not $supaCli) {
        throw "LOCAL mode requested, but Supabase CLI is not installed on this machine."
    }
    supabase start
}

Write-Host "[2/7] Checking frontend dependencies..." -ForegroundColor Cyan
if (-not (Test-Path (Join-Path $Root "frontend\node_modules"))) {
    Push-Location (Join-Path $Root "frontend")
    npm install
    Pop-Location
}

Write-Host "[3/8] Starting Docker Desktop & OCR microservice..." -ForegroundColor Cyan
& (Join-Path $Root "start-docker.ps1") -TimeoutSeconds 45
if ($LASTEXITCODE -ne 0) {
    Write-Host "      [WARN] Continuing without OCR container (Docker daemon not ready)." -ForegroundColor Yellow
}

Write-Host "[4/8] Checking & applying pending Supabase migrations..." -ForegroundColor Cyan
& $PyExe (Join-Path $Root "scripts\run_migrations.py")
if ($LASTEXITCODE -ne 0) {
    Write-Host "      [WARN] Migration runner returned exit code $LASTEXITCODE; continuing with verify_db." -ForegroundColor Yellow
}
& $PyExe (Join-Path $Root "scripts\verify_db.py")

$pids = @{}

Write-Host "[5/8] Starting FastAPI Backend (http://127.0.0.1:8000)..." -ForegroundColor Cyan
$port8000 = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
if ($port8000) {
    Write-Host "      Port 8000 is already active (PID $($port8000[0].OwningProcess)); reusing running backend." -ForegroundColor Yellow
} else {
    $beProc = Start-Process -FilePath $PyExe `
        -ArgumentList "-m", "uvicorn", "app.main:app", "--app-dir", "backend", "--reload", "--host", "127.0.0.1", "--port", "8000" `
        -WorkingDirectory $Root `
        -RedirectStandardOutput (Join-Path $LogsDir "backend.out.log") `
        -RedirectStandardError (Join-Path $LogsDir "backend.err.log") `
        -PassThru
    $pids["backend"] = $beProc.Id
}

Write-Host "[5/7] Verifying Backend Readiness (/health)..." -ForegroundColor Cyan
$beReady = $false
for ($i = 0; $i -lt 20; $i++) {
    try {
        $h = Invoke-WebRequest -Uri "http://127.0.0.1:8000/health" -TimeoutSec 2 -UseBasicParsing
        if ($h.StatusCode -eq 200) { $beReady = $true; break }
    } catch {}
    Start-Sleep -Seconds 1
}
if (-not $beReady) {
    Write-Host "      [ERROR] Backend failed to respond on http://127.0.0.1:8000/health" -ForegroundColor Red
}

Write-Host "[6/7] Starting Vite Frontend (http://127.0.0.1:5173)..." -ForegroundColor Cyan
$port5173 = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue
if ($port5173) {
    Write-Host "      Port 5173 is already active (PID $($port5173[0].OwningProcess)); reusing running frontend." -ForegroundColor Yellow
} else {
    $feProc = Start-Process -FilePath "cmd.exe" `
        -ArgumentList "/c", "cd /d `"$Root\frontend`" && npm run dev -- --host 127.0.0.1 --port 5173" `
        -WorkingDirectory (Join-Path $Root "frontend") `
        -RedirectStandardOutput (Join-Path $LogsDir "frontend.out.log") `
        -RedirectStandardError (Join-Path $LogsDir "frontend.err.log") `
        -PassThru
    $pids["frontend"] = $feProc.Id
}

$pids | ConvertTo-Json | Set-Content -Path $PidFile -Encoding UTF8

for ($i = 0; $i -lt 15; $i++) {
    try {
        $fe = Invoke-WebRequest -Uri "http://127.0.0.1:5173/" -TimeoutSec 2 -UseBasicParsing
        if ($fe.StatusCode -eq 200) { break }
    } catch {}
    Start-Sleep -Seconds 1
}

Write-Host "[7/7] Final Service Verification..." -ForegroundColor Cyan
& (Join-Path $Root "check-services.ps1")
