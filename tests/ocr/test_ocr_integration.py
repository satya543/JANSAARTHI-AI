"""Real Dockerized Tesseract OCR end-to-end tests (EN / HI / TE / PDF / RAG).

Run when `jansaarthi-ocr` is running on http://localhost:8002:
    pytest tests/ocr/test_ocr_integration.py -v
"""

from __future__ import annotations

import io
import os
import time
from pathlib import Path

import httpx
import pytest
from PIL import Image, ImageDraw, ImageFont

OCR_URL = os.getenv("OCR_SERVICE_URL", "http://127.0.0.1:8002").rstrip("/")


def _ocr_is_up() -> bool:
    try:
        r = httpx.get(f"{OCR_URL}/health", timeout=3.0)
        return r.status_code == 200
    except httpx.HTTPError:
        return False


def _load_font(candidates: list[str], size: int = 34) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


EN_FONTS = [
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\segoeui.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]
HI_FONTS = [
    r"C:\Windows\Fonts\Nirmala.ttf",
    r"C:\Windows\Fonts\mangal.ttf",
    r"C:\Windows\Fonts\aparaj.ttf",
]
TE_FONTS = [
    r"C:\Windows\Fonts\Nirmala.ttf",
    r"C:\Windows\Fonts\gautami.ttf",
]


def _render_text_image(
    lines: list[str],
    font_candidates: list[str],
    size: int = 36,
    bg: str = "white",
    rotate_deg: int = 0,
    width: int = 1200,
    height: int = 420,
) -> Image.Image:
    img = Image.new("RGB", (width, height), color=bg)
    draw = ImageDraw.Draw(img)
    font = _load_font(font_candidates, size=size)
    y = 40
    for line in lines:
        draw.text((40, y), line, fill="black", font=font)
        y += int(size * 1.6)
    if rotate_deg:
        img = img.rotate(rotate_deg, expand=True, fillcolor=bg)
    return img


def _image_to_bytes(img: Image.Image, fmt: str = "PNG") -> bytes:
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


def _images_to_pdf_bytes(images: list[Image.Image]) -> bytes:
    buf = io.BytesIO()
    rgb_imgs = [im.convert("RGB") for im in images]
    rgb_imgs[0].save(buf, format="PDF", save_all=True, append_images=rgb_imgs[1:], resolution=200.0)
    return buf.getvalue()


pytestmark = pytest.mark.skipif(not _ocr_is_up(), reason=f"OCR container not reachable at {OCR_URL}")


def test_ocr_health_and_languages():
    r = httpx.get(f"{OCR_URL}/health", timeout=10.0)
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    for lang in ("eng", "hin", "tel"):
        assert lang in body["languages"]
    assert body["missing_required_languages"] == []


def test_english_image_ocr():
    img = _render_text_image(
        [
            "PM-KISAN Government Scheme",
            "Annual Benefit: Rs. 6000",
            "Eligibility: Small and marginal farmers",
        ],
        EN_FONTS,
        size=34,
    )
    t0 = time.perf_counter()
    r = httpx.post(
        f"{OCR_URL}/ocr/extract",
        files={"file": ("english_sample.png", _image_to_bytes(img), "image/png")},
        data={"languages": "eng"},
        timeout=30.0,
    )
    elapsed = time.perf_counter() - t0
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "ok"
    assert body["page_count"] == 1
    assert "PM-KISAN" in body["text"]
    assert "6000" in body["text"]
    assert elapsed < 30.0


def test_hindi_image_ocr():
    img = _render_text_image(
        [
            "प्रधानमंत्री किसान सम्मान निधि योजना",
            "वार्षिक लाभ 6000 रुपये",
        ],
        HI_FONTS,
        size=38,
    )
    r = httpx.post(
        f"{OCR_URL}/ocr/extract",
        files={"file": ("hindi_sample.png", _image_to_bytes(img), "image/png")},
        data={"languages": "hin"},
        timeout=30.0,
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "ok"
    assert len(body["text"].strip()) > 5
    # Verify Devanagari characters extracted
    assert any("\u0900" <= ch <= "\u097F" for ch in body["text"])


def test_telugu_image_ocr():
    img = _render_text_image(
        [
            "ప్రధాన మంత్రి కిసాన్ సమ్మాన్ నిధి",
            "రైతులకు వార్షిక సహాయం 6000 రూపాయలు",
        ],
        TE_FONTS,
        size=38,
    )
    r = httpx.post(
        f"{OCR_URL}/ocr/extract",
        files={"file": ("telugu_sample.png", _image_to_bytes(img), "image/png")},
        data={"languages": "tel"},
        timeout=30.0,
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "ok"
    assert len(body["text"].strip()) > 5
    # Verify Telugu script characters extracted
    assert any("\u0C00" <= ch <= "\u0C7F" for ch in body["text"])


def test_multipage_scanned_pdf_ocr():
    p1 = _render_text_image(["Page One: Income Certificate", "Annual Income Limit Rs 250000"], EN_FONTS)
    p2 = _render_text_image(["Page Two: Required Documents", "Aadhaar Card and Ration Card"], EN_FONTS)
    pdf_bytes = _images_to_pdf_bytes([p1, p2])
    r = httpx.post(
        f"{OCR_URL}/ocr/extract",
        files={"file": ("scanned_multipage.pdf", pdf_bytes, "application/pdf")},
        data={"languages": "eng"},
        timeout=60.0,
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["page_count"] == 2
    assert body["pages"][0]["page"] == 1
    assert body["pages"][1]["page"] == 2
    assert "Income" in body["pages"][0]["text"]
    assert "Aadhaar" in body["pages"][1]["text"]


def test_validation_rejects_bad_inputs():
    # Invalid extension
    r_ext = httpx.post(
        f"{OCR_URL}/ocr/extract",
        files={"file": ("bad.exe", b"MZ1234", "application/octet-stream")},
        data={"languages": "eng"},
        timeout=10.0,
    )
    assert r_ext.status_code == 400

    # Invalid language
    r_lang = httpx.post(
        f"{OCR_URL}/ocr/extract",
        files={"file": ("doc.png", _image_to_bytes(Image.new("RGB", (50, 50), "white")), "image/png")},
        data={"languages": "eng+invalid"},
        timeout=10.0,
    )
    assert r_lang.status_code == 400

    # Corrupted PDF header
    r_pdf = httpx.post(
        f"{OCR_URL}/ocr/extract",
        files={"file": ("corrupt.pdf", b"NOT-A-PDF", "application/pdf")},
        data={"languages": "eng"},
        timeout=10.0,
    )
    assert r_pdf.status_code == 400

    # Blank image -> explicit no_text_detected status
    r_empty = httpx.post(
        f"{OCR_URL}/ocr/extract",
        files={"file": ("blank.png", _image_to_bytes(Image.new("RGB", (300, 120), "white")), "image/png")},
        data={"languages": "eng"},
        timeout=15.0,
    )
    assert r_empty.status_code == 200
    assert r_empty.json()["status"] == "no_text_detected"
