"""Shared pytest fixtures creating synthetic PDFs and images for testing."""

from __future__ import annotations

from pathlib import Path

import fitz  # PyMuPDF
import pytest
from PIL import Image, ImageDraw


@pytest.fixture
def sample_scheme_pdf(tmp_path: Path) -> Path:
    """Create a 2-page synthetic Indian government scheme notification PDF."""
    pdf_path = tmp_path / "pm_kisan_notification_2025.pdf"
    doc = fitz.open()

    page1 = doc.new_page()
    page1.insert_text(
        (50, 60),
        (
            "Ministry of Agriculture and Farmers Welfare\n"
            "Government Notification No: GO/AGRI/2025/104\n"
            "Dated: 15-01-2025\n"
            "Effective from: 01-02-2025\n\n"
            "1. Eligibility Criteria\n"
            "All small and marginal farmer families having cultivable landholding up to 2 hectares are eligible.\n"
            "Annual family income must not exceed Rs. 2,00,000.\n"
            "Financial assistance of Rs. 6,000 per year is provided in three equal installments.\n"
        ),
        fontsize=11,
    )

    page2 = doc.new_page()
    page2.insert_text(
        (50, 60),
        (
            "2. Required Documents\n"
            "Applicants must submit Aadhaar Card, Land Record (Patta/Khatauni), and Bank Passbook with IFSC.\n\n"
            "3. Important Dates and Application Procedure\n"
            "Last date for online registration is 31-03-2025.\n"
            "Step 1: Visit the official PM-KISAN portal.\n"
            "Step 2: Enter Applicant Name, Aadhaar Number, and Bank Account details.\n"
        ),
        fontsize=11,
    )

    doc.save(str(pdf_path))
    doc.close()
    return pdf_path


@pytest.fixture
def updated_scheme_pdf(tmp_path: Path) -> Path:
    """Create a second notification PDF with conflicting deadline and monetary limit."""
    pdf_path = tmp_path / "pm_kisan_amendment_2026.pdf"
    doc = fitz.open()
    page1 = doc.new_page()
    page1.insert_text(
        (50, 60),
        (
            "Ministry of Agriculture and Farmers Welfare\n"
            "Government Notification No: GO/AGRI/2026/210\n"
            "Dated: 10-01-2026\n"
            "Effective from: 01-02-2026\n\n"
            "1. Revised Financial Benefit\n"
            "Financial assistance is revised to Rs. 8,000 per year.\n"
            "Required Documents: Aadhaar Card, Land Record, Income Certificate, and Ration Card.\n"
            "Last date for online registration is 30-06-2026.\n"
        ),
        fontsize=11,
    )
    doc.save(str(pdf_path))
    doc.close()
    return pdf_path


@pytest.fixture
def synthetic_image_path(tmp_path: Path) -> Path:
    """Create a synthetic PNG image for OCR testing."""
    img_path = tmp_path / "synthetic_aadhaar_card.png"
    img = Image.new("RGB", (600, 300), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.text((20, 20), "UIDAI Synthetic Test Document", fill=(0, 0, 0))
    img.save(str(img_path))
    return img_path


@pytest.fixture
def scanned_pdf_path(tmp_path: Path, synthetic_image_path: Path) -> Path:
    """Create a PDF containing only an image (no embedded text) to test scanned-PDF OCR."""
    pdf_path = tmp_path / "scanned_notice.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_image(fitz.Rect(20, 20, 500, 260), filename=str(synthetic_image_path))
    doc.save(str(pdf_path))
    doc.close()
    return pdf_path
