$ErrorActionPreference = "SilentlyContinue"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
docker info --format "{{.ServerVersion}}" *> $null
if ($LASTEXITCODE -eq 0) {
    docker compose -f (Join-Path $Root "docker\ocr-compose.yml") down | Out-Null
    Write-Host "Stopped JANSAARTHI-AI OCR container." -ForegroundColor Green
}
