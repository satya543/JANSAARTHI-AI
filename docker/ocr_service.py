"""Production-Ready Multilingual Tesseract OCR Microservice (EN / HI / TE).

Supports PNG, JPG, JPEG, TIFF, and single/multi-page PDF (including scanned PDFs).
Security notes:
- Never log raw extracted citizen PII text.
- Validate file extensions, MIME types, file size, and requested language codes.
- No shell execution or path traversal; all image/PDF processing uses BytesIO.
"""

from __future__ import annotations

import io
import logging
import os
import time
from pathlib import Path
from typing import Any

import pytesseract
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pdf2image import convert_from_bytes, pdfinfo_from_bytes
from PIL import Image, ImageOps, UnidentifiedImageError
from pytesseract import Output

logger = logging.getLogger("jansaarthi.ocr")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

MAX_FILE_BYTES = int(os.getenv("OCR_MAX_FILE_BYTES", str(10 * 1024 * 1024)))
MAX_PDF_PAGES = int(os.getenv("OCR_MAX_PDF_PAGES", "25"))
DEFAULT_DPI = int(os.getenv("OCR_DPI", "220"))
ALLOWED_LANGS = frozenset({"eng", "hin", "tel"})
ALLOWED_EXTENSIONS = frozenset({".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff"})
ALLOWED_MIME_PREFIXES = (
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/tiff",
)

app = FastAPI(title="JANSAARTHI-AI OCR Service", version="1.1.0")


def _validate_languages(languages: str) -> str:
    parts = [p.strip().lower() for p in (languages or "").split("+") if p.strip()]
    if not parts:
        raise HTTPException(status_code=400, detail="At least one OCR language must be specified.")
    invalid = [p for p in parts if p not in ALLOWED_LANGS]
    if invalid:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported OCR language(s): {', '.join(invalid)}. Allowed: eng, hin, tel.",
        )
    # Deduplicate preserving order
    return "+".join(dict.fromkeys(parts))


def _safe_filename(raw_name: str | None) -> str:
    return Path(raw_name or "document").name


def _preprocess_image(img: Image.Image) -> Image.Image:
    """Apply EXIF orientation fix, grayscale conversion, autocontrast, and low-res upscale."""
    img = ImageOps.exif_transpose(img)
    gray = ImageOps.grayscale(img)
    gray = ImageOps.autocontrast(gray, cutoff=1)
    w, h = gray.size
    if w > 0 and h > 0 and max(w, h) < 1000:
        scale = min(2.0, 1200.0 / max(w, h))
        gray = gray.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
    return gray


def _ocr_single_image(img: Image.Image, lang_spec: str, page_number: int) -> dict[str, Any]:
    processed = _preprocess_image(img)
    try:
        data = pytesseract.image_to_data(
            processed,
            lang=lang_spec,
            output_type=Output.DICT,
            timeout=60,
        )
        words: list[str] = []
        confs: list[float] = []
        line_text: dict[tuple[int, int, int], list[str]] = {}
        text_items = data.get("text", [])
        conf_items = data.get("conf", [])
        block_nums = data.get("block_num", [])
        paragraph_nums = data.get("par_num", [])
        line_nums = data.get("line_num", [])
        for index, (txt, conf) in enumerate(zip(text_items, conf_items)):
            cleaned = (txt or "").strip()
            if cleaned:
                words.append(cleaned)
                line_key = (
                    block_nums[index] if index < len(block_nums) else 0,
                    paragraph_nums[index] if index < len(paragraph_nums) else 0,
                    line_nums[index] if index < len(line_nums) else 0,
                )
                line_text.setdefault(line_key, []).append(cleaned)
                try:
                    c_val = float(conf)
                    if c_val >= 0:
                        confs.append(c_val)
                except (TypeError, ValueError):
                    pass
        # image_to_data already contains the recognized text. Reuse it instead of
        # launching Tesseract a second time for image_to_string, which doubled OCR
        # latency on the small Render instance.
        full_text = "\n".join(" ".join(parts) for parts in line_text.values())
        avg_conf = round(sum(confs) / len(confs), 2) if confs else None
        status = "ok" if full_text.strip() else "empty"
        return {
            "page": page_number,
            "char_count": len(full_text),
            "word_count": len(words),
            "confidence": avg_conf,
            "text": full_text,
            "status": status,
            "error": None if status == "ok" else "No readable text detected on page.",
        }
    except RuntimeError as exc:
        return {
            "page": page_number,
            "char_count": 0,
            "word_count": 0,
            "confidence": None,
            "text": "",
            "status": "error",
            "error": f"OCR processing error: {type(exc).__name__}",
        }


@app.get("/health")
def health() -> dict[str, Any]:
    langs = pytesseract.get_languages(config="")
    missing = sorted(ALLOWED_LANGS - set(langs))
    return {
        "status": "ok" if not missing else "degraded",
        "languages": sorted(langs),
        "missing_required_languages": missing,
        "tesseract_version": str(pytesseract.get_tesseract_version()),
    }


@app.post("/ocr/extract")
async def extract_text(
    file: UploadFile = File(...),  # noqa: B008 - FastAPI dependency declaration
    languages: str = Form("eng+hin+tel"),
) -> dict[str, Any]:
    started = time.perf_counter()
    lang_spec = _validate_languages(languages)
    safe_name = _safe_filename(file.filename)
    ext = Path(safe_name).suffix.lower()
    content_type = (file.content_type or "").lower()

    if ext not in ALLOWED_EXTENSIONS and not any(content_type.startswith(p) for p in ALLOWED_MIME_PREFIXES):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext or content_type}'. Allowed: PDF, PNG, JPG, JPEG, TIFF.",
        )

    raw = await file.read(MAX_FILE_BYTES + 1)
    if not raw:
        raise HTTPException(status_code=400, detail="Empty file uploaded.")
    if len(raw) > MAX_FILE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed size of {MAX_FILE_BYTES // (1024 * 1024)} MB.",
        )

    is_pdf = ext == ".pdf" or content_type == "application/pdf"
    pages_out: list[dict[str, Any]] = []

    if is_pdf:
        if not raw.startswith(b"%PDF"):
            raise HTTPException(status_code=400, detail="Invalid or corrupted PDF header.")
        try:
            page_count = int(pdfinfo_from_bytes(raw).get("Pages", "0"))
            if page_count < 1:
                raise HTTPException(status_code=422, detail="PDF contains no renderable pages.")
            for idx in range(1, min(page_count, MAX_PDF_PAGES) + 1):
                images = convert_from_bytes(raw, dpi=DEFAULT_DPI, first_page=idx, last_page=idx)
                if not images:
                    continue
                img = images[0]
                try:
                    pages_out.append(_ocr_single_image(img, lang_spec, page_number=idx))
                finally:
                    img.close()
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(
                status_code=422,
                detail=f"Failed to rasterize PDF for OCR ({type(exc).__name__}).",
            ) from exc
    else:
        try:
            with Image.open(io.BytesIO(raw)) as img:
                pages_out.append(_ocr_single_image(img, lang_spec, page_number=1))
        except UnidentifiedImageError as exc:
            raise HTTPException(status_code=400, detail="Invalid or corrupted image file.") from exc
        except Exception as exc:
            raise HTTPException(
                status_code=422,
                detail=f"Failed to decode image for OCR ({type(exc).__name__}).",
            ) from exc

    elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
    has_text = any(p["status"] == "ok" for p in pages_out)
    overall_status = "ok" if has_text else "no_text_detected"

    logger.info(
        "OCR completed pages=%d lang=%s status=%s elapsed_ms=%.1f",
        len(pages_out),
        lang_spec,
        overall_status,
        elapsed_ms,
    )
    return {
        "filename": safe_name,
        "requested_languages": languages,
        "languages": lang_spec,
        "page_count": len(pages_out),
        "status": overall_status,
        "processing_time_ms": elapsed_ms,
        "pages": pages_out,
        "text": "\n\n".join(p["text"] for p in pages_out if p["text"]),
    }
