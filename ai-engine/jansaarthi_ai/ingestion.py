"""Document ingestion pipeline: PyMuPDF PDF text, pdfplumber tables, Tesseract OCR, cleaning & chunking."""

from __future__ import annotations

import hashlib
import logging
import re
import unicodedata
import uuid
from collections.abc import Callable
from pathlib import Path

from jansaarthi_ai.config import AIConfig, get_ai_config
from jansaarthi_ai.embeddings import compute_content_hash
from jansaarthi_ai.multilingual import detect_language
from jansaarthi_ai.schemas import (
    OCR_DISCLAIMER,
    DocumentChunk,
    DocumentMetadata,
    ExtractedTable,
    PageContent,
    ProcessedDocument,
)
from jansaarthi_ai.security import ensure_identity_consent

SUPPORTED_EXTENSIONS: frozenset[str] = frozenset({".pdf", ".png", ".jpg", ".jpeg", ".webp"})
logger = logging.getLogger(__name__)
_PAGE_NUMBER_LINE_RE = re.compile(r"^\s*(?:page\s*)?\d+\s*(?:of\s*\d+)?\s*$", re.IGNORECASE)
_NOTIFICATION_NO_RE = re.compile(
    r"(?:G\.?O\.?\s*(?:Ms\.?|Rt\.?)?\s*No\.?|Notification\s*No\.?|Circular\s*No\.?|F\.?\s*No\.?)\s*[:\-]?\s*([A-Za-z0-9/\.\-]+)",
    re.IGNORECASE,
)
_DATE_RE = re.compile(
    r"\b(\d{4}-\d{2}-\d{2}|\d{1,2}[/\-\.]\d{1,2}[/\-\.]\d{2,4}|\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4})\b",
    re.IGNORECASE,
)


class UnsupportedDocumentError(ValueError):
    """Raised when an uploaded file is unsupported, empty, corrupt, or exceeds size limits."""


def clean_extracted_text(text: str) -> str:
    """Normalize Unicode (NFC for EN/HI/TE), repair hyphenations, and drop page-number noise."""
    if not text:
        return ""
    normalized = unicodedata.normalize("NFC", text)
    # Repair line-break hyphenations like "eligi-\nbility" -> "eligibility"
    normalized = re.sub(r"([A-Za-z])-\s*\n\s*([A-Za-z])", r"\1\2", normalized)
    cleaned_lines: list[str] = []
    for line in normalized.splitlines():
        stripped = line.strip()
        if not stripped:
            cleaned_lines.append("")
            continue
        if _PAGE_NUMBER_LINE_RE.match(stripped):
            continue
        cleaned_lines.append(re.sub(r"[ \t]+", " ", stripped))
    # Collapse excessive blank lines
    collapsed = re.sub(r"\n{3,}", "\n\n", "\n".join(cleaned_lines))
    return collapsed.strip()


def classify_document_type(text: str, file_name: str = "") -> str:
    """Rule-assisted document classifier (prioritizing notifications/guidelines over mentions of IDs)."""
    sample = f"{file_name}\n{text[:2500]}".lower()
    if any(k in sample for k in ("notification", "g.o.", "circular", "gazette")):
        return "government_notification"
    if any(k in sample for k in ("guideline", "eligibility criteria", "required documents")):
        return "scheme_guideline"
    if any(k in sample for k in ("application form", "applicant name", "declaration")):
        return "application_form"
    if any(k in sample for k in ("aadhaar", "uidai")):
        return "aadhaar_card"
    if "income tax department" in sample or "permanent account number" in sample:
        return "pan_card"
    if "income certificate" in sample and "certify" in sample:
        return "income_certificate"
    if "caste certificate" in sample or "community certificate" in sample:
        return "caste_certificate"
    if "ration card" in sample or "bpl card" in sample:
        return "ration_card"
    if any(k in sample for k in ("pattadar", "khatauni", "ror", "land record")):
        return "land_record"
    if "scheme" in sample or "scholarship" in sample:
        return "scheme_guideline"
    return "other"


def _extract_metadata_hints(full_text: str) -> dict[str, str | None]:
    notif_match = _NOTIFICATION_NO_RE.search(full_text)
    issuing = None
    for line in full_text.splitlines()[:20]:
        low = line.lower()
        if any(k in low for k in ("ministry of", "department of", "government of", "govt. of")):
            issuing = line.strip()
            break

    pub_date = None
    eff_date = None
    for line in full_text.splitlines():
        low = line.lower()
        m = _DATE_RE.search(line)
        if not m:
            continue
        if pub_date is None and any(k in low for k in ("dated", "published", "issued")):
            pub_date = m.group(1)
        if eff_date is None and any(k in low for k in ("effective", "applicable from", "w.e.f")):
            eff_date = m.group(1)

    title = None
    for line in full_text.splitlines():
        s = line.strip()
        if len(s) >= 8:
            title = s[:180]
            break

    jurisdiction = None
    low_full = full_text.lower()
    if "andhra pradesh" in low_full:
        jurisdiction = "Andhra Pradesh"
    elif "telangana" in low_full:
        jurisdiction = "Telangana"
    elif "government of india" in low_full or "central scheme" in low_full:
        jurisdiction = "Central / All India"

    return {
        "title": title,
        "notification_number": notif_match.group(1) if notif_match else None,
        "issuing_authority": issuing,
        "publication_date": pub_date,
        "effective_date": eff_date,
        "jurisdiction": jurisdiction,
    }


def semantic_chunk_pages(
    pages: list[PageContent],
    document_id: str,
    chunk_size: int = 700,
    chunk_overlap: int = 120,
    scheme_id: str | None = None,
    extra_metadata: dict | None = None,
) -> list[DocumentChunk]:
    """Structure-aware semantic chunker preserving exact page numbers and table rows."""
    chunks: list[DocumentChunk] = []
    chunk_index = 0
    base_meta = dict(extra_metadata or {})

    for page in pages:
        sections: list[str] = []
        if page.cleaned_text:
            sections.extend(p.strip() for p in page.cleaned_text.split("\n\n") if p.strip())
        for tbl in page.tables:
            table_lines = [" | ".join(cell.strip() for cell in row) for row in tbl.rows if any(row)]
            if table_lines:
                caption = f"Table ({tbl.caption}): " if tbl.caption else "Table: "
                sections.append(caption + "\n".join(table_lines))

        if not sections:
            continue

        buffer = ""
        for para in sections:
            candidate = f"{buffer}\n\n{para}".strip() if buffer else para
            if len(candidate) <= chunk_size:
                buffer = candidate
            else:
                if buffer:
                    chunks.append(
                        DocumentChunk(
                            chunk_id=f"{document_id}-p{page.page_number}-c{chunk_index}",
                            document_id=document_id,
                            content_hash=compute_content_hash(buffer),
                            text=buffer,
                            page_number=page.page_number,
                            chunk_index=chunk_index,
                            language=page.language,
                            scheme_id=scheme_id,
                            section_hint=buffer.splitlines()[0][:80] if buffer else None,
                            metadata={**base_meta, "scheme_id": scheme_id, "ocr_used": page.ocr_used},
                        )
                    )
                    chunk_index += 1
                    overlap_tail = buffer[-chunk_overlap:].strip() if chunk_overlap > 0 else ""
                    buffer = f"{overlap_tail}\n\n{para}".strip() if overlap_tail else para
                else:
                    # Single paragraph exceeds chunk_size -> slice cleanly
                    for start in range(0, len(para), max(1, chunk_size - chunk_overlap)):
                        slice_text = para[start : start + chunk_size].strip()
                        if not slice_text:
                            continue
                        chunks.append(
                            DocumentChunk(
                                chunk_id=f"{document_id}-p{page.page_number}-c{chunk_index}",
                                document_id=document_id,
                                content_hash=compute_content_hash(slice_text),
                                text=slice_text,
                                page_number=page.page_number,
                                chunk_index=chunk_index,
                                language=page.language,
                                scheme_id=scheme_id,
                                section_hint=slice_text.splitlines()[0][:80],
                                metadata={**base_meta, "scheme_id": scheme_id, "ocr_used": page.ocr_used},
                            )
                        )
                        chunk_index += 1
                    buffer = ""

        if buffer:
            chunks.append(
                DocumentChunk(
                    chunk_id=f"{document_id}-p{page.page_number}-c{chunk_index}",
                    document_id=document_id,
                    content_hash=compute_content_hash(buffer),
                    text=buffer,
                    page_number=page.page_number,
                    chunk_index=chunk_index,
                    language=page.language,
                    scheme_id=scheme_id,
                    section_hint=buffer.splitlines()[0][:80],
                    metadata={**base_meta, "scheme_id": scheme_id, "ocr_used": page.ocr_used},
                )
            )
            chunk_index += 1

    return chunks


class DocumentIngestionPipeline:
    """Ingest PDFs, scanned PDFs, images, and tables with OCR and page-level provenance."""

    def __init__(
        self,
        config: AIConfig | None = None,
        ocr_callable: Callable[[bytes, str], str] | None = None,
    ) -> None:
        self.config = config or get_ai_config()
        self._ocr_callable = ocr_callable

    def _run_ocr(self, image_bytes: bytes) -> tuple[str, str]:
        """Run injectable OCR callable, Docker OCR microservice (when OCR_SERVICE_URL is set), or local pytesseract."""
        if self._ocr_callable is not None:
            return self._ocr_callable(image_bytes, self.config.tesseract_lang), "custom_ocr"

        if self.config.ocr_service_url.startswith("http"):
            try:
                import httpx

                url = f"{self.config.ocr_service_url.rstrip('/')}/ocr/extract"
                with httpx.Client(timeout=self.config.request_timeout_seconds) as client:
                    resp = client.post(
                        url,
                        files={"file": ("page.png", image_bytes, "image/png")},
                        data={"languages": self.config.tesseract_lang},
                    )
                    resp.raise_for_status()
                    payload = resp.json()
                    pages = payload.get("pages") or []
                    text = "\n\n".join(str(p.get("text", "")) for p in pages)
                    return text, "docker_ocr_service"
            except Exception as exc:  # noqa: BLE001
                logger.warning("Docker OCR service unavailable (%s); falling back locally.", type(exc).__name__)

        try:
            import io

            import pytesseract  # type: ignore[import-untyped]
            from PIL import Image  # type: ignore[import-untyped]

            with Image.open(io.BytesIO(image_bytes)) as img:
                text = pytesseract.image_to_string(img, lang=self.config.tesseract_lang)
            return text or "", "tesseract"
        except Exception:  # noqa: BLE001
            return "", "tesseract_unavailable"

    def _extract_tables_pdfplumber(self, file_path: Path) -> dict[int, list[ExtractedTable]]:
        tables_by_page: dict[int, list[ExtractedTable]] = {}
        try:
            import pdfplumber  # type: ignore[import-untyped]

            with pdfplumber.open(str(file_path)) as pdf:
                for page_idx, page in enumerate(pdf.pages, start=1):
                    extracted = page.extract_tables() or []
                    for tbl in extracted:
                        rows = [[str(c or "").strip() for c in row] for row in tbl if row]
                        if rows:
                            tables_by_page.setdefault(page_idx, []).append(
                                ExtractedTable(page_number=page_idx, rows=rows)
                            )
        except Exception as exc:  # noqa: BLE001
            # Table extraction failure should not block primary text ingestion.
            logger.warning("pdfplumber table extraction skipped for %s: %s", file_path.name, exc)
        return tables_by_page

    def ingest_file(
        self,
        file_path: str | Path,
        document_id: str | None = None,
        declared_type: str | None = None,
        scheme_id: str | None = None,
        version: str | None = None,
        source_url: str | None = None,
        user_consent: bool = False,
    ) -> ProcessedDocument:
        """Process a PDF or image file into cleaned pages and semantic chunks."""
        path = Path(file_path)
        if not path.exists() or not path.is_file():
            raise UnsupportedDocumentError(f"File not found: {path}")

        ext = path.suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            raise UnsupportedDocumentError(
                f"Unsupported file extension '{ext}'. Allowed: {sorted(SUPPORTED_EXTENSIONS)}."
            )

        file_bytes = path.read_bytes()
        if len(file_bytes) == 0:
            raise UnsupportedDocumentError("Uploaded file is empty.")
        if len(file_bytes) > self.config.max_upload_bytes:
            raise UnsupportedDocumentError(
                f"File exceeds maximum allowed size of {self.config.upload_max_size_mb} MB."
            )

        if declared_type:
            ensure_identity_consent(declared_type, user_consent)

        doc_id = document_id or f"doc-{uuid.uuid4().hex[:12]}"
        sha256_hash = hashlib.sha256(file_bytes).hexdigest()
        warnings: list[str] = []
        pages: list[PageContent] = []
        unreadable_pages: list[int] = []
        any_ocr_used = False

        if ext == ".pdf":
            import fitz  # type: ignore[import-untyped]

            try:
                pdf_doc = fitz.open(stream=file_bytes, filetype="pdf")
            except Exception as exc:
                raise UnsupportedDocumentError(f"Invalid or corrupt PDF file: {exc}") from exc

            tables_map = self._extract_tables_pdfplumber(path)
            try:
                for page_num in range(1, len(pdf_doc) + 1):
                    page = pdf_doc[page_num - 1]
                    raw_text = page.get_text("text") or ""
                    ocr_used = False
                    ocr_engine: str | None = None
                    if len(raw_text.strip()) < 25:
                        # Scanned PDF page fallback -> OCR rendered pixmap
                        pix = page.get_pixmap(dpi=self.config.ocr_dpi)
                        ocr_text, ocr_engine = self._run_ocr(pix.tobytes("png"))
                        if ocr_text.strip():
                            raw_text = ocr_text
                            ocr_used = True
                            any_ocr_used = True
                        elif ocr_engine == "tesseract_unavailable":
                            warnings.append(
                                f"Page {page_num} appears scanned but OCR engine (Tesseract) is unavailable."
                            )

                    cleaned = clean_extracted_text(raw_text)
                    unreadable = len(cleaned) < 10 and not tables_map.get(page_num)
                    if unreadable:
                        unreadable_pages.append(page_num)
                    pages.append(
                        PageContent(
                            page_number=page_num,
                            raw_text=raw_text,
                            cleaned_text=cleaned,
                            language=detect_language(cleaned),
                            ocr_used=ocr_used,
                            ocr_engine=ocr_engine,
                            tables=tables_map.get(page_num, []),
                            unreadable_warning=unreadable,
                        )
                    )
            finally:
                pdf_doc.close()
        else:
            # Image document -> OCR
            ocr_text, ocr_engine = self._run_ocr(file_bytes)
            any_ocr_used = True
            if ocr_engine == "tesseract_unavailable":
                warnings.append("Image OCR requested but Tesseract binary is not installed.")
            cleaned = clean_extracted_text(ocr_text)
            unreadable = len(cleaned) < 10
            if unreadable:
                unreadable_pages.append(1)
            pages.append(
                PageContent(
                    page_number=1,
                    raw_text=ocr_text,
                    cleaned_text=cleaned,
                    language=detect_language(cleaned),
                    ocr_used=True,
                    ocr_engine=ocr_engine,
                    unreadable_warning=unreadable,
                )
            )

        combined_text = "\n\n".join(p.cleaned_text for p in pages if p.cleaned_text)
        doc_type = declared_type or classify_document_type(combined_text, path.name)
        ensure_identity_consent(doc_type, user_consent)
        hints = _extract_metadata_hints(combined_text)

        metadata = DocumentMetadata(
            document_id=doc_id,
            file_name=path.name,
            file_extension=ext,
            file_size_bytes=len(file_bytes),
            sha256_hash=sha256_hash,
            page_count=max(1, len(pages)),
            detected_language=detect_language(combined_text),
            document_type=doc_type,
            scheme_id=scheme_id,
            version=version,
            title=hints["title"],
            notification_number=hints["notification_number"],
            issuing_authority=hints["issuing_authority"],
            jurisdiction=hints["jurisdiction"],
            publication_date=hints["publication_date"],
            effective_date=hints["effective_date"],
            source_url=source_url,
            ocr_used=any_ocr_used,
            unreadable_pages=unreadable_pages,
            ocr_disclaimer=OCR_DISCLAIMER,
        )

        chunks = semantic_chunk_pages(
            pages=pages,
            document_id=doc_id,
            chunk_size=self.config.chunk_size,
            chunk_overlap=self.config.chunk_overlap,
            scheme_id=scheme_id,
            extra_metadata={
                "file_name": path.name,
                "title": metadata.title or path.name,
                "notification_number": metadata.notification_number,
                "source_url": source_url,
                "document_type": doc_type,
            },
        )
        return ProcessedDocument(metadata=metadata, pages=pages, chunks=chunks, warnings=warnings)

    def ingest_text(
        self,
        text: str,
        document_id: str,
        title: str | None = None,
        scheme_id: str | None = None,
        version: str | None = None,
        notification_number: str | None = None,
        issuing_authority: str | None = None,
        jurisdiction: str | None = None,
        publication_date: str | None = None,
        effective_date: str | None = None,
        source_url: str | None = None,
        document_type: str = "government_notification",
        user_consent: bool = False,
    ) -> ProcessedDocument:
        """Ingest raw/pre-extracted text directly (useful for scheme guidelines & unit tests)."""
        ensure_identity_consent(document_type, user_consent)
        cleaned = clean_extracted_text(text)
        lang = detect_language(cleaned)
        page = PageContent(page_number=1, raw_text=text, cleaned_text=cleaned, language=lang)
        hints = _extract_metadata_hints(cleaned)

        metadata = DocumentMetadata(
            document_id=document_id,
            file_name=f"{document_id}.txt",
            file_extension=".txt",
            file_size_bytes=len(text.encode("utf-8")),
            sha256_hash=compute_content_hash(cleaned),
            page_count=1,
            detected_language=lang,
            document_type=document_type,
            scheme_id=scheme_id,
            version=version,
            title=title or hints["title"] or document_id,
            notification_number=notification_number or hints["notification_number"],
            issuing_authority=issuing_authority or hints["issuing_authority"],
            jurisdiction=jurisdiction or hints["jurisdiction"],
            publication_date=publication_date or hints["publication_date"],
            effective_date=effective_date or hints["effective_date"],
            source_url=source_url,
            ocr_used=False,
        )
        chunks = semantic_chunk_pages(
            pages=[page],
            document_id=document_id,
            chunk_size=self.config.chunk_size,
            chunk_overlap=self.config.chunk_overlap,
            scheme_id=scheme_id,
            extra_metadata={
                "title": metadata.title,
                "notification_number": metadata.notification_number,
                "source_url": source_url,
                "document_type": document_type,
            },
        )
        return ProcessedDocument(metadata=metadata, pages=[page], chunks=chunks)
