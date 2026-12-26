@echo off
setlocal
echo ============================================================
echo   JANSAARTHI-AI - Dockerized Tesseract OCR 5.5.0 Launcher
echo ============================================================
where docker >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Docker CLI not found in PATH.
  exit /b 1
)
docker compose -f docker\ocr-compose.yml up -d --build
if errorlevel 1 (
  echo [ERROR] Failed to start Docker OCR service. Ensure Docker Desktop is running.
  exit /b 1
)
echo [OK] OCR service starting on http://127.0.0.1:8002
endlocal
