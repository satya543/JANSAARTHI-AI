"""Phase 1 & 8 tests: PDF extraction, Image OCR, Scanned PDF OCR, Language, Classification, Invalid files."""

from __future__ import annotations

from pathlib import Path

import pytest
from ai_engine.models.schemas import DocumentType, LanguageCode
from ai_engine.processing import (
    DocumentProcessor,
    UnsupportedFileError,
    detect_language,
)
from ai_engine.security.pii import OCR_AUTHENTICITY_DISCLAIMER


def test_pdf_extraction_preserves_pages_and_metadata(sample_scheme_pdf: Path):
    processor = DocumentProcessor()
    doc = processor.process_file(str(sample_scheme_pdf), document_id="doc-1")

    assert doc.metadata.document_id == "doc-1"
    assert doc.metadata.page_count == 2
    assert doc.metadata.document_type == DocumentType.GOVERNMENT_NOTIFICATION
    assert doc.metadata.detected_language == LanguageCode.EN
    assert doc.metadata.notification_number == "GO/AGRI/2025/104"
    assert doc.metadata.issued_date == "15-01-2025"
    assert doc.metadata.effective_date == "01-02-2025"
    assert len(doc.pages) == 2
    assert doc.pages[0].page_number == 1
    assert "Rs. 6,000" in doc.pages[0].cleaned_text
    assert doc.pages[1].page_number == 2
    assert "31-03-2025" in doc.pages[1].cleaned_text


def test_image_ocr_and_authenticity_disclaimer(synthetic_image_path: Path):
    # Inject deterministic OCR function so test doesn't depend on local tesseract binary
    def fake_ocr(_img, _lang):
        return (
            "Government Notification No: TEST/2026/01\n"
            "Dated: 12-02-2026\n"
            "Eligibility: Residents with annual income below Rs. 1,50,000."
        )

    processor = DocumentProcessor(ocr_fn=fake_ocr)
    doc = processor.process_file(str(synthetic_image_path), document_id="img-1")

    assert doc.metadata.ocr_used is True
    assert doc.metadata.ocr_disclaimer == OCR_AUTHENTICITY_DISCLAIMER
    assert OCR_AUTHENTICITY_DISCLAIMER in doc.warnings
    assert "Rs. 1,50,000" in doc.full_cleaned_text


def test_scanned_pdf_triggers_ocr_fallback(scanned_pdf_path: Path):
    def fake_ocr(_img, _lang):
        return "Scanned Government Circular No: CIRC/99\nLast date: 25-05-2026"

    processor = DocumentProcessor(ocr_fn=fake_ocr)
    doc = processor.process_file(str(scanned_pdf_path), document_id="scan-1")

    assert doc.metadata.ocr_used is True
    assert doc.pages[0].ocr_used is True
    assert "25-05-2026" in doc.pages[0].cleaned_text


def test_language_detection_en_hi_te():
    assert detect_language("PM-KISAN scheme eligibility criteria") == LanguageCode.EN
    assert detect_language("प्रधानमंत्री किसान योजना के लिए पात्रता क्या है?") == LanguageCode.HI
    assert detect_language("పీఎం కిసాన్ పథకం అర్హత నిబంధనలు ఏమిటి?") == LanguageCode.TE


def test_invalid_files_raise_unsupported_file_error(tmp_path: Path):
    processor = DocumentProcessor()

    # Unsupported extension
    txt_file = tmp_path / "notes.txt"
    txt_file.write_text("hello", encoding="utf-8")
    with pytest.raises(UnsupportedFileError):
        processor.process_file(str(txt_file))

    # Empty PDF
    empty_pdf = tmp_path / "empty.pdf"
    empty_pdf.write_bytes(b"")
    with pytest.raises(UnsupportedFileError):
        processor.process_file(str(empty_pdf))

    # Corrupted PDF
    bad_pdf = tmp_path / "corrupt.pdf"
    bad_pdf.write_bytes(b"not a real pdf binary")
    with pytest.raises(UnsupportedFileError):
        processor.process_file(str(bad_pdf))
