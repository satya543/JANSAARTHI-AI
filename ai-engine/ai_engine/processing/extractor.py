"""Document extraction for PDFs, scanned PDFs, and images (PNG/JPG/JPEG).

Uses PyMuPDF (fitz) for fast page-by-page text & rasterization, pdfplumber for
table extraction, and Tesseract OCR (with optional PaddleOCR support) for
images and scanned PDF pages.
"""

from __future__ import annotations

import hashlib
import logging
import re
import uuid
from collections.abc import Callable
from pathlib import Path

import fitz  # PyMuPDF
import pdfplumber
import pytesseract
from PIL import Image, UnidentifiedImageError

from ai_engine.config import AIEngineConfig, get_config
from ai_engine.models.schemas import (
    DocumentMetadata,
    DocumentType,
    ExtractedTable,
    PageContent,
    ProcessedDocument,
)
from ai_engine.processing.classifier import classify_document
from ai_engine.processing.cleaner import clean_text
from ai_engine.processing.language import detect_language
from ai_engine.security.pii import (
    IDENTITY_DOCUMENT_TYPES,
    OCR_AUTHENTICITY_DISCLAIMER,
    ensure_identity_consent,
    redact_pii,
)

logger = logging.getLogger(__name__)


class UnsupportedFileError(ValueError):
    """Raised when an uploaded file has an unsupported type, size, or is unreadable."""


_NOTIF_NO_RE = re.compile(
    r"(?i)(?:notification\s*no\.?|g\.o\.ms\.?\s*no\.?|circular\s*no\.?|memo\s*no\.?)\s*[:\-]?\s*([A-Z0-9/\-]{3,40})"
)
_DATE_RE = re.compile(
    r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4})\b",
    re.IGNORECASE,
)
_MINISTRY_RE = re.compile(
    r"(?im)^.*?(?:Ministry of [A-Za-z &]+|Department of [A-Za-z &]+|Government of [A-Za-z ]+).*$"
)


def _run_tesseract_ocr(image: Image.Image, lang: str = "eng") -> str:
    """Run Tesseract OCR on a PIL Image, falling back gracefully if binary is missing."""
    try:
        return pytesseract.image_to_string(image, lang=lang)
    except pytesseract.TesseractError:
        # Fallback to English-only if traineddata for hin/tel is not installed
        try:
            return pytesseract.image_to_string(image, lang="eng")
        except (pytesseract.TesseractError, OSError, RuntimeError) as exc:
            logger.warning("Tesseract OCR failed: %s", redact_pii(str(exc)))
            return ""
    except pytesseract.TesseractNotFoundError:
        logger.warning("Tesseract binary not found in PATH; OCR skipped.")
        return ""
    except (OSError, RuntimeError, ValueError) as exc:
        logger.warning("Unexpected OCR error: %s", redact_pii(str(exc)))
        return ""


class DocumentProcessor:
    """Extracts text, tables, metadata, language, and classification from documents."""

    def __init__(
        self,
        config: AIEngineConfig | None = None,
        ocr_fn: Callable[[Image.Image, str], str] | None = None,
    ) -> None:
        self.config = config or get_config()
        self.ocr_fn = ocr_fn or _run_tesseract_ocr

    def process_file(
        self,
        file_path: str,
        document_id: str | None = None,
        declared_type: str | None = None,
        user_consent: bool = False,
    ) -> ProcessedDocument:
        """Process a PDF or image file and return a structured ProcessedDocument."""
        path = Path(file_path)
        if not path.exists() or not path.is_file():
            raise UnsupportedFileError(f"File not found: {path.name}")

        ext = path.suffix.lower()
        if ext not in self.config.supported_extensions:
            raise UnsupportedFileError(
                f"Unsupported file extension '{ext}'. Supported: {', '.join(self.config.supported_extensions)}"
            )

        file_bytes = path.read_bytes()
        if not file_bytes:
            raise UnsupportedFileError(f"Uploaded file '{path.name}' is empty.")

        if len(file_bytes) > self.config.max_upload_bytes:
            raise UnsupportedFileError(
                f"File '{path.name}' exceeds maximum allowed size of {self.config.upload_max_size_mb} MB."
            )

        if declared_type:
            ensure_identity_consent(declared_type, user_consent=user_consent)

        sha256_hash = hashlib.sha256(file_bytes).hexdigest()
        doc_id = document_id or str(uuid.uuid4())
        warnings: list[str] = []

        if ext == ".pdf":
            pages, pdf_meta = self._process_pdf(path, warnings)
        else:
            pages = self._process_image(path, warnings)
            pdf_meta = {}

        full_cleaned = "\n\n".join(
            p.cleaned_text for p in pages if p.cleaned_text.strip()
        ).strip()

        detected_lang = detect_language(full_cleaned)
        classified_type = classify_document(full_cleaned, file_name=path.name)
        if declared_type:
            try:
                classified_type = DocumentType(declared_type.strip().lower())
            except ValueError:
                pass

        # Enforce consent if the document is classified as an identity document
        if classified_type.value in IDENTITY_DOCUMENT_TYPES:
            ensure_identity_consent(classified_type.value, user_consent=user_consent)

        ocr_used = any(p.ocr_used for p in pages)
        if ocr_used:
            warnings.append(OCR_AUTHENTICITY_DISCLAIMER)

        notif_no = self._extract_notification_number(full_cleaned)
        issued_date, effective_date = self._extract_dates(full_cleaned)
        ministry = self._extract_ministry(full_cleaned)
        title = pdf_meta.get("title") or self._infer_title(full_cleaned, path.name)

        metadata = DocumentMetadata(
            document_id=doc_id,
            file_name=path.name,
            file_extension=ext,
            file_size_bytes=len(file_bytes),
            sha256_hash=sha256_hash,
            page_count=max(1, len(pages)),
            detected_language=detected_lang,
            document_type=classified_type,
            title=title,
            notification_number=notif_no,
            issued_date=issued_date,
            effective_date=effective_date,
            ministry_or_department=ministry,
            ocr_used=ocr_used,
            ocr_disclaimer=OCR_AUTHENTICITY_DISCLAIMER if ocr_used else "",
        )

        logger.info(
            "Processed document id=%s name=%s pages=%d lang=%s type=%s ocr=%s",
            doc_id,
            path.name,
            metadata.page_count,
            detected_lang.value,
            classified_type.value,
            ocr_used,
        )

        return ProcessedDocument(
            metadata=metadata,
            pages=pages,
            full_cleaned_text=full_cleaned,
            warnings=warnings,
        )

    def _process_pdf(
        self, path: Path, warnings: list[str]
    ) -> tuple[list[PageContent], dict]:
        """Extract text, tables, and scanned-page OCR from a PDF."""
        pages: list[PageContent] = []
        pdf_meta: dict = {}

        try:
            doc = fitz.open(str(path))
        except (OSError, RuntimeError, ValueError) as exc:
            raise UnsupportedFileError(f"Invalid or corrupted PDF '{path.name}': {exc}") from exc

        try:
            raw_meta = doc.metadata or {}
            if raw_meta.get("title"):
                pdf_meta["title"] = str(raw_meta["title"]).strip()

            tables_by_page = self._extract_pdf_tables(path)

            for idx, page in enumerate(doc, start=1):
                raw_text = page.get_text("text") or ""
                ocr_used = False
                ocr_engine = None

                # If page has negligible embedded text, treat as scanned page and run OCR
                if len(raw_text.strip()) < 25:
                    pix = page.get_pixmap(dpi=200)
                    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                    ocr_text = self.ocr_fn(img, self.config.tesseract_lang)
                    if ocr_text.strip():
                        raw_text = ocr_text
                        ocr_used = True
                        ocr_engine = self.config.ocr_engine
                    elif not raw_text.strip():
                        warnings.append(
                            f"Page {idx} yielded no extractable text (OCR returned empty)."
                        )

                cleaned = clean_text(raw_text)
                lang = detect_language(cleaned)
                pages.append(
                    PageContent(
                        page_number=idx,
                        raw_text=raw_text,
                        cleaned_text=cleaned,
                        ocr_used=ocr_used,
                        ocr_engine=ocr_engine,
                        language=lang,
                        tables=tables_by_page.get(idx, []),
                    )
                )
        finally:
            doc.close()

        return pages, pdf_meta

    def _extract_pdf_tables(self, path: Path) -> dict:
        """Extract structured tables per page using pdfplumber."""
        tables_by_page = {}
        try:
            with pdfplumber.open(str(path)) as pdf:
                for idx, page in enumerate(pdf.pages, start=1):
                    extracted = page.extract_tables() or []
                    page_tables: list[ExtractedTable] = []
                    for tbl in extracted:
                        cleaned_rows = [
                            [clean_text(cell or "") for cell in row]
                            for row in tbl
                            if any((cell or "").strip() for cell in row)
                        ]
                        if cleaned_rows:
                            page_tables.append(
                                ExtractedTable(page_number=idx, rows=cleaned_rows)
                            )
                    if page_tables:
                        tables_by_page[idx] = page_tables
        except (OSError, ValueError, RuntimeError) as exc:
            logger.debug("pdfplumber table extraction skipped: %s", redact_pii(str(exc)))
        return tables_by_page

    def _process_image(self, path: Path, warnings: list[str]) -> list[PageContent]:
        """Extract text from a PNG/JPG/JPEG image using OCR."""
        try:
            with Image.open(path) as img:
                rgb_img = img.convert("RGB")
                raw_text = self.ocr_fn(rgb_img, self.config.tesseract_lang)
        except (UnidentifiedImageError, OSError) as exc:
            raise UnsupportedFileError(f"Invalid or corrupted image '{path.name}': {exc}")

        cleaned = clean_text(raw_text)
        if not cleaned:
            warnings.append("Image OCR returned empty text; image may be blank or low resolution.")

        return [
            PageContent(
                page_number=1,
                raw_text=raw_text,
                cleaned_text=cleaned,
                ocr_used=True,
                ocr_engine=self.config.ocr_engine,
                language=detect_language(cleaned),
                tables=[],
            )
        ]

    @staticmethod
    def _extract_notification_number(text: str) -> str | None:
        m = _NOTIF_NO_RE.search(text)
        return m.group(1).strip() if m else None

    @staticmethod
    def _extract_dates(text: str) -> tuple[str | None, str | None]:
        issued = None
        effective = None
        for line in text.splitlines():
            low = line.lower()
            m = _DATE_RE.search(line)
            if not m:
                continue
            if ("effective" in low or "w.e.f" in low or "applicable from" in low) and not effective:
                effective = m.group(1)
            elif ("date" in low or "dated" in low or "issued" in low) and not issued:
                issued = m.group(1)
        if not issued:
            m = _DATE_RE.search(text)
            if m:
                issued = m.group(1)
        return issued, effective

    @staticmethod
    def _extract_ministry(text: str) -> str | None:
        m = _MINISTRY_RE.search(text[:1500])
        return m.group(0).strip() if m else None

    @staticmethod
    def _infer_title(text: str, fallback_name: str) -> str:
        for line in text.splitlines():
            stripped = line.strip()
            if 6 <= len(stripped) <= 140:
                return stripped
        return fallback_name
