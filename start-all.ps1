$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

$LogsDir = Join-Path $Root "logs"
if (-not (Test-Path $LogsDir)) { New-Item -ItemType Directory -Path $LogsDir | Out-Null }
$PidFile = Join-Path $LogsDir "dev-pids.json"

Write-Host "[1/6] Checking Python, Node.js, and npm..." -ForegroundColor Cyan
$PyExe = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $PyExe)) {
    throw "Canonical .venv not found at $PyExe. Create it with: py -3.12 -m venv .venv"
}
& node --version | Out-Null
& npm --version | Out-Null

Write-Host "[2/6] Checking frontend dependencies..." -ForegroundColor Cyan
if (-not (Test-Path (Join-Path $Root "frontend\node_modules"))) {
    Push-Location (Join-Path $Root "frontend")
    npm install
    Pop-Location
}

Write-Host "[3/6] Checking Docker & OCR service (optional if Docker Desktop is stopped)..." -ForegroundColor Cyan
$dockerCmd = Get-Command docker -ErrorAction SilentlyContinue
if ($dockerCmd) {
    docker info --format "{{.ServerVersion}}" *> $null
    if ($LASTEXITCODE -ne 0) {
        $dockerDesktop = "C:\Program Files\Docker\Docker\Docker Desktop.exe"
        if (Test-Path $dockerDesktop) {
            Write-Host "      Attempting to launch Docker Desktop..." -ForegroundColor Yellow
            Start-Process $dockerDesktop
            Start-Sleep -Seconds 5
        }
    }
    docker info --format "{{.ServerVersion}}" *> $null
    if ($LASTEXITCODE -eq 0) {
        docker compose -f (Join-Path $Root "docker\ocr-compose.yml") up -d | Out-Null
    } else {
        Write-Host "      [WARN] Docker daemon not running. OCR (:8002) will remain UNAVAILABLE until Docker Desktop starts." -ForegroundColor Yellow
    }
}

$pids = @{}

Write-Host "[4/6] Starting FastAPI Backend (http://127.0.0.1:8000)..." -ForegroundColor Cyan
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

Write-Host "[5/6] Starting Vite Frontend (http://127.0.0.1:5173)..." -ForegroundColor Cyan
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

Write-Host "[6/6] Waiting for health endpoints..." -ForegroundColor Cyan
for ($i = 0; $i -lt 15; $i++) {
    try {
        $h = Invoke-WebRequest -Uri "http://127.0.0.1:8000/health" -TimeoutSec 2 -UseBasicParsing
        if ($h.StatusCode -eq 200) { break }
    } catch {}
    Start-Sleep -Seconds 1
}

& (Join-Path $Root "check-services.ps1")
