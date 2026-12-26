@echo off
setlocal
echo ============================================================
echo   JANSAARTHI-AI - Safely Stopping Local Dev Servers
echo ============================================================

echo [INFO] Stopping FastAPI backend listening on 127.0.0.1:8000 (if running)...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8000 " ^| findstr "LISTENING"') do (
  echo [INFO] Stopping PID %%a on port 8000
  taskkill /PID %%a /T /F >nul 2>nul
)

echo [INFO] Stopping Vite frontend listening on port 5173 (if running)...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":5173 " ^| findstr "LISTENING"') do (
  echo [INFO] Stopping PID %%a on port 5173
  taskkill /PID %%a /T /F >nul 2>nul
)

echo [OK] Dev server cleanup complete.
endlocal
