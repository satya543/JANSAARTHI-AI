$ErrorActionPreference = "SilentlyContinue"
$dockerCmd = Get-Command docker -ErrorAction SilentlyContinue
if (-not $dockerCmd) {
    Write-Host "DOCKER: NOT INSTALLED" -ForegroundColor Red
    exit 1
}
docker info --format "{{.ServerVersion}}" *> $null
if ($LASTEXITCODE -eq 0) {
    Write-Host "DOCKER: RUNNING" -ForegroundColor Green
    exit 0
}
Write-Host "DOCKER: STOPPED" -ForegroundColor Yellow
exit 2
