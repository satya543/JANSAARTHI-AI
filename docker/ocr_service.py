"""Multilingual Tesseract OCR Microservice (EN / HI / TE) with Scanned PDF Support.

Note: Never log raw extracted citizen PII text.
"""

from __future__ import annotations

import io
import logging
from typing import Any

import pytesseract
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pdf2image import convert_from_bytes
from PIL import Image, ImageOps

logger = logging.getLogger("jansaarthi.ocr")
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="JANSAARTHI-AI OCR Service", version="1.0.0")


@app.get("/health")
def health() -> dict[str, Any]:
    langs = pytesseract.get_languages(config="")
    return {"status": "ok", "languages": langs}


@app.post("/ocr/extract")
async def extract_text(
    file: UploadFile = File(...),
    languages: str = Form("eng+hin+tel"),
) -> dict[str, Any]:
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Empty file uploaded")

    filename = (file.filename or "").lower()
    pages_out: list[dict[str, Any]] = []

    if filename.endswith(".pdf") or file.content_type == "application/pdf":
        images = convert_from_bytes(raw, dpi=220)
        for idx, img in enumerate(images, start=1):
            gray = ImageOps.grayscale(img)
            text = pytesseract.image_to_string(gray, lang=languages)
            pages_out.append({"page": idx, "char_count": len(text), "text": text})
    else:
        img = Image.open(io.BytesIO(raw))
        img = ImageOps.exif_transpose(img)
        gray = ImageOps.grayscale(img)
        text = pytesseract.image_to_string(gray, lang=languages)
        pages_out.append({"page": 1, "char_count": len(text), "text": text})

    logger.info("Processed OCR document pages=%d lang=%s", len(pages_out), languages)
    return {
        "filename": file.filename,
        "languages": languages,
        "page_count": len(pages_out),
        "pages": pages_out,
    }
