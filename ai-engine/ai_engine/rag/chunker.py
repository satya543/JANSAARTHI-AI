"""Structure-aware semantic chunking that preserves page numbers and metadata."""

from __future__ import annotations

import re
from typing import List, Optional

from ai_engine.models.schemas import DocumentChunk, PageContent, ProcessedDocument

_HEADING_RE = re.compile(
    r"^(?:\d+(?:\.\d+)*[\.\)]\s+|[A-Z][A-Z0-9 &/\-]{3,60}:?$|Section\s+\d+|Eligibility|Documents\s+Required|Application\s+Procedure|Important\s+Dates)",
    re.IGNORECASE,
)


class SemanticChunker:
    """Splits ProcessedDocument pages into overlapping semantic chunks."""

    def __init__(self, chunk_size: int = 700, chunk_overlap: int = 120) -> None:
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk_document(
        self,
        doc: ProcessedDocument,
        scheme_id: Optional[str] = None,
    ) -> List[DocumentChunk]:
        """Chunk each page independently so page_number citations remain exact."""
        chunks: List[DocumentChunk] = []
        chunk_counter = 0

        for page in doc.pages:
            page_text = self._compose_page_text(page)
            if not page_text.strip():
                continue

            segments = self._split_by_headings_and_paragraphs(page_text)
            current_heading: Optional[str] = None
            buffer = ""

            for seg in segments:
                if _HEADING_RE.match(seg.strip()) and len(seg.strip()) <= 90:
                    if buffer.strip():
                        for piece in self._window_split(buffer.strip()):
                            chunks.append(
                                self._make_chunk(
                                    doc, page, chunk_counter, piece, current_heading, scheme_id
                                )
                            )
                            chunk_counter += 1
                        buffer = ""
                    current_heading = seg.strip()
                    buffer = seg.strip()
                    continue

                candidate = f"{buffer}\n{seg}".strip() if buffer else seg.strip()
                if len(candidate) <= self.chunk_size:
                    buffer = candidate
                else:
                    if buffer.strip():
                        for piece in self._window_split(buffer.strip()):
                            chunks.append(
                                self._make_chunk(
                                    doc, page, chunk_counter, piece, current_heading, scheme_id
                                )
                            )
                            chunk_counter += 1
                    # Carry tail overlap into next buffer
                    tail = buffer[-self.chunk_overlap :].strip() if buffer else ""
                    buffer = f"{tail}\n{seg}".strip() if tail else seg.strip()

            if buffer.strip():
                for piece in self._window_split(buffer.strip()):
                    chunks.append(
                        self._make_chunk(
                            doc, page, chunk_counter, piece, current_heading, scheme_id
                        )
                    )
                    chunk_counter += 1

        return chunks

    @staticmethod
    def _compose_page_text(page: PageContent) -> str:
        parts = [page.cleaned_text.strip()] if page.cleaned_text.strip() else []
        for idx, tbl in enumerate(page.tables, start=1):
            table_lines = [" | ".join(row) for row in tbl.rows if row]
            if table_lines:
                parts.append(f"[Table {idx}]\n" + "\n".join(table_lines))
        return "\n\n".join(parts)

    @staticmethod
    def _split_by_headings_and_paragraphs(text: str) -> List[str]:
        blocks: List[str] = []
        for para in text.split("\n\n"):
            lines = [ln.strip() for ln in para.splitlines() if ln.strip()]
            if not lines:
                continue
            if len(lines) > 1 and _HEADING_RE.match(lines[0]):
                blocks.append(lines[0])
                blocks.append("\n".join(lines[1:]))
            else:
                blocks.append("\n".join(lines))
        return blocks

    def _window_split(self, text: str) -> List[str]:
        if len(text) <= self.chunk_size:
            return [text]
        pieces: List[str] = []
        start = 0
        step = max(1, self.chunk_size - self.chunk_overlap)
        while start < len(text):
            end = min(len(text), start + self.chunk_size)
            pieces.append(text[start:end].strip())
            if end >= len(text):
                break
            start += step
        return pieces

    @staticmethod
    def _make_chunk(
        doc: ProcessedDocument,
        page: PageContent,
        chunk_index: int,
        text: str,
        heading: Optional[str],
        scheme_id: Optional[str],
    ) -> DocumentChunk:
        return DocumentChunk(
            chunk_id=f"{doc.metadata.document_id}::p{page.page_number}::c{chunk_index}",
            document_id=doc.metadata.document_id,
            source_name=doc.metadata.file_name,
            page_number=page.page_number,
            chunk_index=chunk_index,
            text=text,
            section_heading=heading,
            language=page.language,
            document_type=doc.metadata.document_type,
            metadata={
                "title": doc.metadata.title or doc.metadata.file_name,
                "notification_number": doc.metadata.notification_number,
                "issued_date": doc.metadata.issued_date,
                "effective_date": doc.metadata.effective_date,
                "scheme_id": scheme_id,
            },
        )
