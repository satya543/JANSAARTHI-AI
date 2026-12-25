# JANSAARTHI-AI — Dockerized Multilingual Tesseract OCR Verification

**Laptop:** `24501A0580`  
**Date:** 2026-12-25  
**Branch:** `integration/team-consolidation`  
**Image:** `jansaarthi-ocr:1.0.0` (based on `python:3.11-slim`, Tesseract `5.5.0`, Poppler `pdf2image`)

## 1. Architecture & Hardening

- **Dockerfile (`docker/Dockerfile.ocr`):**
  - Installs `tesseract-ocr`, `poppler-utils`, `libgl1`, `libglib2.0-0` with `Acquire::Retries=5`.
  - Sets `TESSDATA_PREFIX=/usr/share/tesseract-ocr/5/tessdata`.
  - Copies verified `eng.traineddata`, `hin.traineddata`, and `tel.traineddata` from `docker/tessdata/` (SHA-256 verified against `C:\Users\J SATYA\Downloads\tessdata`; binaries excluded from Git via `.gitignore`).
  - Pins all Python dependencies including `python-multipart==0.0.20`, `fastapi==0.115.12`, `uvicorn==0.34.0`, `pytesseract==0.3.13`, `pillow==11.1.0`, `pdf2image==1.17.0`, `pypdf==5.4.0`.
  - Runs as non-root user `ocruser` (`uid 10001`).
- **Compose (`docker/ocr-compose.yml`):**
  - Binds port to `127.0.0.1:8002:8002` on dedicated bridge network `jansaarthi-net`.
  - `read_only: true`, `tmpfs: /tmp:size=256M`, `no-new-privileges:true`, `cpus: "2.0"`, `mem_limit: 1536m`.
  - No Docker socket mounted; no API keys or secrets baked into image.
- **Service (`docker/ocr_service.py` v1.1.0):**
  - Supports PNG, JPG, JPEG, TIFF, and single/multi-page PDF (including scanned PDFs).
  - Enforces 10 MB max size, 25-page PDF cap, MIME/extension checks, PDF header check, and language whitelist (`eng`, `hin`, `tel`).
  - Preprocessing: EXIF transpose, grayscale, autocontrast, low-res LANCZOS upscale.
  - Returns structured JSON: `filename`, `requested_languages`, `languages`, `page_count`, `status`, `processing_time_ms`, `pages[]` (with `page`, `char_count`, `word_count`, `confidence`, `text`, `status`, `error`), and combined `text`.
  - Logs metadata only (`pages`, `lang`, `status`, `elapsed_ms`) — never raw citizen PII text.

## 2. Language Data Integrity (`docker/tessdata/`)

| File | Size (bytes) | SHA-256 Prefix | Matches Downloads |
| :--- | ---: | :--- | :---: |
| `eng.traineddata` | `23,466,654` | `DAA0C97D651C19FB...` | Yes |
| `hin.traineddata` | `1,651,010` | `CC76D09FA4FED1C7...` | Yes |
| `tel.traineddata` | `3,315,170` | `7D092812889DC8BB...` | Yes |

## 3. Docker Daemon Diagnosis & Build

- **Initial state:** Docker Desktop (`4.103.0`, installed under `C:\Users\J SATYA\AppData\Local\Programs\DockerDesktop\`) was stopped (`docker-desktop` WSL2 distro `Stopped`, `dockerDesktopLinuxEngine` pipe unavailable).
- **Resolution:** Launched Docker Desktop (`ServerVersion=29.10.2`, `linux/amd64`), built `jansaarthi-ocr:1.0.0`, and started `jansaarthi-ocr` cleanly.
- **Health check:**
  ```json
  {"status":"ok","languages":["eng","hin","osd","tel"],"missing_required_languages":[],"tesseract_version":"5.5.0"}
  ```
- **`docker exec jansaarthi-ocr tesseract --list-langs`:**
  ```text
  eng
  hin
  osd
  tel
  ```

## 4. Real OCR Test Results (`tests/ocr/test_ocr_integration.py`)

**6 / 6 PASSED in 7.31s** against the live `jansaarthi-ocr` container:

| Test | Language / Format | Latency | Result |
| :--- | :--- | ---: | :---: |
| `test_ocr_health_and_languages` | Health + `eng`, `hin`, `tel` | — | **PASS** |
| `test_english_image_ocr` | `eng` PNG | `489.6 ms` | **PASS** |
| `test_hindi_image_ocr` | `hin` PNG (Devanagari verified) | `226.5 ms` | **PASS** |
| `test_telugu_image_ocr` | `tel` PNG (Telugu script verified) | `336.1 ms` | **PASS** |
| `test_multipage_scanned_pdf_ocr` | 2-page scanned PDF (`eng`) | `1540.5 ms` | **PASS** |
| `test_validation_rejects_bad_inputs` | Bad ext / lang / corrupt PDF / blank PNG | `352.0 ms` (blank) | **PASS** |

## 5. End-to-End Pipeline Verification (OCR → Jina v3 → Gemini)

Executed live against the running `jansaarthi-ocr` container + `backend/.env` cloud keys:

```text
1. OCR -> INGEST OK: pages=1, ocr_engines=['docker_ocr_service'], indexed_chunks=1
2. JINA EMBED OK: vector_store_count=1 (dim=1024)
3. RAG -> GEMINI OK: refusal=False, confidence=0.6281, citations=1, provider=gemini, model=gemini-3.5-flash-lite
   Answer: 'Based on the official notification provided:\n\n* **Annual family income limit:** Rs. 2,50,000\n* **Last date to apply:** 2026-10-31\n\nIf you need further details, please check the official portal. Please note that I cannot guarantee government approval.'
```

- **Cleanup verified:** `docker compose -f docker/ocr-compose.yml down` exited `0` (container and `jansaarthi-net` removed cleanly).
- **Bug caught & fixed:** `ai-engine/jansaarthi_ai/backend_compat.py:140` referenced `ans.refused`; fixed to `ans.safe_refusal_triggered` with `ans.confidence`.

## 6. Start / Stop Commands

```powershell
# Build image
docker compose -f docker/ocr-compose.yml build

# Start container
docker compose -f docker/ocr-compose.yml up -d

# Verify health & languages
docker exec jansaarthi-ocr tesseract --list-langs
curl.exe http://127.0.0.1:8002/health

# Run real OCR integration tests
.\.venv\Scripts\pytest.exe tests/ocr/test_ocr_integration.py -v

# Stop and remove container
docker compose -f docker/ocr-compose.yml down
```

## 7. Known Limitations
- Container tests use synthesized clean images and scanned PDFs; real-world mobile photos with heavy skew/shadows may require manual re-capture or deskewing.
- No accuracy guarantee of 100% is claimed for complex handwritten or low-resolution Devanagari/Telugu documents.
