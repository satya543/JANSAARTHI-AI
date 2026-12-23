"""Document upload / storage / AI processing service."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import logging
import os
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import UploadFile

from app.core.config import Settings
from app.core.exceptions import (
    AIServiceError,
    AIServiceTimeoutError,
    BadRequestError,
    NotFoundError,
    PayloadTooLargeError,
    UnsupportedMediaTypeError,
)
from app.models.enums import DocumentStatus, DocumentType
from app.repositories.documents import DocumentRepository
from app.schemas.ai import (
    AIExplainRequest,
    AIExtractRequest,
    AIProcessRequest,
    AIQuestionRequest,
    AISummarizeRequest,
    AskDocumentRequest,
    DocumentAnswerResponse,
    DocumentExplanationResponse,
    DocumentExtractionResponse,
    DocumentSummaryResponse,
    ExplainDocumentRequest,
    ExtractDocumentRequest,
    SummarizeDocumentRequest,
)
from app.services.ai_client import AIServiceProtocol
from app.utils.files import (
    extension_for_content_type,
    sanitize_filename,
    validate_content_signature,
)
from app.utils.pagination import build_page
from app.utils.time import utcnow
from app.utils.validators import parse_object_id

logger = logging.getLogger(__name__)


class DocumentService:
    def __init__(self, db: Any, settings: Settings) -> None:
        self.documents = DocumentRepository(db)
        self.settings = settings

    # ------------------------------------------------------------------
    # Access helpers
    # ------------------------------------------------------------------
    async def _get_owned(self, user_id: str, document_id: str) -> dict[str, Any]:
        document = await self.documents.find_by_id(document_id)
        if document is None or document.get("user_id") != str(user_id):
            raise NotFoundError("Document not found", "document_not_found")
        return document

    def _resolve_storage_path(self, document: dict[str, Any]) -> Path:
        base_dir = Path(self.settings.upload_dir).resolve()
        target = (base_dir / document["storage_path"]).resolve()
        if base_dir != target and base_dir not in target.parents:
            raise NotFoundError("Document not found", "document_not_found")
        return target

    async def _read_content_base64(self, document: dict[str, Any]) -> str:
        path = self._resolve_storage_path(document)

        def _read() -> bytes:
            return path.read_bytes()

        try:
            raw = await asyncio.to_thread(_read)
        except FileNotFoundError as exc:
            raise NotFoundError(
                "The stored document file is missing", "document_file_missing"
            ) from exc
        return base64.b64encode(raw).decode("ascii")

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    async def upload(
        self, user_id: str, upload_file: UploadFile, document_type: DocumentType
    ) -> dict[str, Any]:
        content_type = (upload_file.content_type or "").split(";")[0].strip().lower()
        allowed = {item.lower() for item in self.settings.allowed_upload_content_types}
        if content_type not in allowed:
            raise UnsupportedMediaTypeError(
                f"Unsupported file type '{content_type or 'unknown'}'. "
                f"Allowed types: {', '.join(sorted(allowed))}",
                "unsupported_file_type",
            )

        max_size = self.settings.max_upload_size_bytes
        try:
            data = await upload_file.read(max_size + 1)
        finally:
            try:
                await upload_file.close()
            except Exception:  # noqa: BLE001
                pass

        if len(data) > max_size:
            raise PayloadTooLargeError(
                f"File exceeds the maximum allowed size of {max_size} bytes",
                "file_too_large",
            )
        if not data:
            raise BadRequestError("Uploaded file is empty", "empty_file")
        if not validate_content_signature(content_type, data[:32]):
            raise UnsupportedMediaTypeError(
                "File content does not match the declared content type",
                "invalid_file_signature",
            )

        extension = extension_for_content_type(content_type)
        original_filename = sanitize_filename(
            upload_file.filename, fallback=f"document{extension}"
        )
        if not Path(original_filename).suffix:
            original_filename = f"{original_filename}{extension}"

        stored_filename = f"{uuid4().hex}{extension}"
        relative_path = f"{str(user_id)}/{stored_filename}"
        base_dir = Path(self.settings.upload_dir).resolve()
        target_path = base_dir / str(user_id) / stored_filename

        def _write() -> None:
            target_path.parent.mkdir(parents=True, exist_ok=True)
            with open(target_path, "wb") as handle:
                handle.write(data)
            try:
                os.chmod(target_path, 0o600)
            except OSError:
                pass

        await asyncio.to_thread(_write)

        now = utcnow()
        document_doc: dict[str, Any] = {
            "user_id": parse_object_id(user_id, "user_id"),
            "original_filename": original_filename,
            "stored_filename": stored_filename,
            "storage_path": relative_path,
            "content_type": content_type,
            "size_bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "document_type": document_type.value,
            "status": DocumentStatus.uploaded.value,
            "ai_metadata": None,
            "created_at": now,
            "updated_at": now,
        }
        try:
            return await self.documents.create(document_doc)
        except Exception:
            # Never leave orphan files behind when metadata persistence fails.
            try:
                target_path.unlink(missing_ok=True)
            except OSError:
                pass
            raise

    async def list_documents(
        self,
        user_id: str,
        *,
        document_type: str | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        skip = (page - 1) * page_size
        docs, total = await self.documents.list_by_user(
            user_id,
            document_type=document_type,
            status=status,
            skip=skip,
            limit=page_size,
        )
        return build_page(docs, total, page, page_size)

    async def get_document(self, user_id: str, document_id: str) -> dict[str, Any]:
        return await self._get_owned(user_id, document_id)

    async def delete_document(self, user_id: str, document_id: str) -> None:
        document = await self._get_owned(user_id, document_id)
        path = self._resolve_storage_path(document)

        def _delete_file() -> None:
            try:
                path.unlink(missing_ok=True)
            except OSError as exc:  # pragma: no cover - filesystem dependent
                logger.warning("Could not remove document file (%s)", type(exc).__name__)

        await asyncio.to_thread(_delete_file)
        await self.documents.delete(document_id)

    # ------------------------------------------------------------------
    # AI operations
    # ------------------------------------------------------------------
    async def _resolve_and_validate_document(
        self, user_id: str, document_id: str
    ) -> tuple[dict[str, Any], str]:
        document = await self._get_owned(user_id, document_id)
        content_base64 = await self._read_content_base64(document)
        return document, content_base64

    async def process_document(
        self,
        user_id: str,
        document_id: str,
        ai_service: AIServiceProtocol,
        *,
        language: str = "en",
    ) -> dict[str, Any]:
        document, content_base64 = await self._resolve_and_validate_document(
            user_id, document_id
        )
        await self.documents.update(
            document_id, {"status": DocumentStatus.processing.value}
        )
        payload = AIProcessRequest(
            document_id=document["id"],
            filename=document["original_filename"],
            content_type=document["content_type"],
            content_base64=content_base64,
            language=language,
        )
        try:
            result = await ai_service.process_document(payload)
        except (AIServiceError, AIServiceTimeoutError):
            await self.documents.update(
                document_id, {"status": DocumentStatus.failed.value}
            )
            raise

        metadata = result.model_dump(mode="json")
        metadata["provider"] = metadata.get("provider") or "ai-service"
        updated = await self.documents.update(
            document_id,
            {"status": DocumentStatus.processed.value, "ai_metadata": metadata},
        )
        if updated is None:  # pragma: no cover - deleted concurrently
            raise NotFoundError("Document not found", "document_not_found")
        return {
            "document_id": document["id"],
            "status": DocumentStatus.processed,
            "ai_metadata": metadata,
        }

    async def ask_question(
        self,
        user_id: str,
        document_id: str,
        payload: AskDocumentRequest,
        ai_service: AIServiceProtocol,
    ) -> dict[str, Any]:
        document, content_base64 = await self._resolve_and_validate_document(
            user_id, document_id
        )
        result = await ai_service.answer_question(
            AIQuestionRequest(
                document_id=document["id"],
                filename=document["original_filename"],
                content_type=document["content_type"],
                content_base64=content_base64,
                question=payload.question,
                language=payload.language,
            )
        )
        return DocumentAnswerResponse(
            document_id=document["id"],
            answer=result.answer,
            language=result.language or payload.language,
            sources=result.sources,
            provider=result.provider or "ai-service",
        ).model_dump(mode="json")

    async def summarize_document(
        self,
        user_id: str,
        document_id: str,
        payload: SummarizeDocumentRequest,
        ai_service: AIServiceProtocol,
    ) -> dict[str, Any]:
        document, content_base64 = await self._resolve_and_validate_document(
            user_id, document_id
        )
        result = await ai_service.summarize(
            AISummarizeRequest(
                document_id=document["id"],
                filename=document["original_filename"],
                content_type=document["content_type"],
                content_base64=content_base64,
                language=payload.language,
                max_length=payload.max_length,
            )
        )
        return DocumentSummaryResponse(
            document_id=document["id"],
            summary=result.summary,
            language=result.language or payload.language,
            provider=result.provider or "ai-service",
        ).model_dump(mode="json")

    async def explain_document(
        self,
        user_id: str,
        document_id: str,
        payload: ExplainDocumentRequest,
        ai_service: AIServiceProtocol,
    ) -> dict[str, Any]:
        document, content_base64 = await self._resolve_and_validate_document(
            user_id, document_id
        )
        result = await ai_service.explain(
            AIExplainRequest(
                document_id=document["id"],
                filename=document["original_filename"],
                content_type=document["content_type"],
                content_base64=content_base64,
                target_language=payload.target_language,
                reading_level=payload.reading_level,
            )
        )
        return DocumentExplanationResponse(
            document_id=document["id"],
            explanation=result.explanation,
            target_language=result.target_language or payload.target_language,
            provider=result.provider or "ai-service",
        ).model_dump(mode="json")

    async def extract_document(
        self,
        user_id: str,
        document_id: str,
        payload: ExtractDocumentRequest,
        ai_service: AIServiceProtocol,
    ) -> dict[str, Any]:
        document, content_base64 = await self._resolve_and_validate_document(
            user_id, document_id
        )
        result = await ai_service.extract(
            AIExtractRequest(
                document_id=document["id"],
                filename=document["original_filename"],
                content_type=document["content_type"],
                content_base64=content_base64,
                fields=payload.fields,
            )
        )
        return DocumentExtractionResponse(
            document_id=document["id"],
            extracted_data=result.extracted_data,
            missing_fields=result.missing_fields,
            provider=result.provider or "ai-service",
        ).model_dump(mode="json")
