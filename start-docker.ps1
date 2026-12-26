param([int]$TimeoutSeconds = 45)
$ErrorActionPreference = "SilentlyContinue"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

$dockerCmd = Get-Command docker -ErrorAction SilentlyContinue
if (-not $dockerCmd) {
    Write-Host "[WARN] Docker CLI not found in PATH." -ForegroundColor Yellow
    exit 1
}

docker info --format "{{.ServerVersion}}" *> $null
if ($LASTEXITCODE -ne 0) {
    $candidates = @(
        (Join-Path $env:LOCALAPPDATA "Programs\DockerDesktop\Docker Desktop.exe"),
        "C:\Program Files\Docker\Docker\Docker Desktop.exe"
    )
    $exe = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
    if ($exe) {
        Write-Host "Launching Docker Desktop ($exe)..." -ForegroundColor Cyan
        Start-Process $exe
        $elapsed = 0
        while ($elapsed -lt $TimeoutSeconds) {
            Start-Sleep -Seconds 3
            $elapsed += 3
            docker info --format "{{.ServerVersion}}" *> $null
            if ($LASTEXITCODE -eq 0) { break }
        }
    } else {
        Write-Host "[WARN] Docker Desktop executable not found." -ForegroundColor Yellow
    }
}

docker info --format "{{.ServerVersion}}" *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "[WARN] Docker daemon did not become ready within ${TimeoutSeconds}s." -ForegroundColor Yellow
    exit 2
}

Write-Host "Docker daemon ready. Starting OCR container..." -ForegroundColor Cyan
docker compose -f (Join-Path $Root "docker\ocr-compose.yml") up -d | Out-Null
exit 0
