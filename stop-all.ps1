$ErrorActionPreference = "SilentlyContinue"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$PidFile = Join-Path $Root "logs\dev-pids.json"

Write-Host "Stopping JANSAARTHI-AI local dev services..." -ForegroundColor Cyan
if (Test-Path $PidFile) {
    $pids = Get-Content $PidFile | ConvertFrom-Json
    foreach ($prop in $pids.PSObject.Properties) {
        if ($prop.Value) {
            taskkill /PID $prop.Value /T /F *> $null
            Write-Host ("  Stopped tracked {0} process (PID {1})" -f $prop.Name, $prop.Value)
        }
    }
    Remove-Item $PidFile -Force
}

foreach ($port in @(8000, 5173)) {
    $conns = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    foreach ($c in $conns) {
        taskkill /PID $c.OwningProcess /T /F *> $null
        Write-Host ("  Stopped listener on port {0} (PID {1})" -f $port, $c.OwningProcess)
    }
}
Write-Host "Done." -ForegroundColor Green
