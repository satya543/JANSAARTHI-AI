# JANSAARTHI-AI — Dockerized Multilingual Tesseract OCR Service

This Docker setup packages **Tesseract 5 OCR**, **Poppler (`pdf2image`)**, and verified trained language data for **English (`eng`)**, **Hindi (`hin`)**, and **Telugu (`tel`)** into a reproducible container.

## Prerequisites
Place `eng.traineddata`, `hin.traineddata`, and `tel.traineddata` inside `docker/tessdata/` (ignored from Git via `.gitignore` to keep the repository lightweight).

## Build & Verify
```bash
cd docker
docker compose -f ocr-compose.yml build
docker run --rm docker-ocr-service tesseract --list-langs
```
Expected output:
```
List of available languages in "/usr/share/tesseract-ocr/5/tessdata/" (3):
eng
hin
tel
```

## Run Service
```bash
docker compose -f ocr-compose.yml up -d
```
- Health check: `GET http://localhost:8002/health`
- Extract text (Image or Multi-page Scanned PDF): `POST http://localhost:8002/ocr/extract` (`file`, `languages=eng+hin+tel`)
