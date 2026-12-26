@echo off
setlocal enabledelayedexpansion

echo ============================================================
echo   JANSAARTHI-AI V3 - Windows Local Development Launcher
echo ============================================================

where python >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python is not installed or not in PATH.
  exit /b 1
)

where node >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Node.js is not installed or not in PATH.
  exit /b 1
)

where npm >nul 2>nul
if errorlevel 1 (
  echo [ERROR] npm is not installed or not in PATH.
  exit /b 1
)

if not exist "backend\.env" (
  if not exist ".env" (
    echo [WARN] Neither backend\.env nor .env found. Copy .env.example before running live integrations.
  )
)

netstat -ano | findstr ":8000 " >nul
if not errorlevel 1 (
  echo [WARN] Port 8000 appears to be in use. Stop existing backend before starting a new one.
)

netstat -ano | findstr ":8002 " >nul
if not errorlevel 1 (
  echo [INFO] OCR service port 8002 is active.
) else (
  echo [INFO] OCR port 8002 is not running. Run start-ocr.bat if Docker OCR is needed.
)

echo [INFO] Checking Python environment...
if exist ".venv\Scripts\python.exe" (
  set PY_EXE=.venv\Scripts\python.exe
) else (
  set PY_EXE=python
)

echo [INFO] Installing/verifying frontend dependencies if missing...
if not exist "frontend\node_modules" (
  pushd frontend && npm install && popd
)

echo [INFO] Starting FastAPI Backend on http://127.0.0.1:8000 ...
start "JANSAARTHI Backend" cmd /k "cd /d %~dp0 && %PY_EXE% -m uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000"

echo [INFO] Starting React Vite Frontend on http://127.0.0.1:5173 ...
start "JANSAARTHI Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

echo [OK] Services launched in separate terminals.
endlocal
