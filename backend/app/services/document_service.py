"""Document upload / Supabase Storage / AI processing service."""

from __future__ import annotations

import base64
import hashlib
import logging
from typing import Any
from uuid import uuid4

from app.core.config import Settings
from app.core.exceptions import (
    AIServiceError,
    AIServiceTimeoutError,
    BadRequestError,
    NotFoundError,
    PayloadTooLargeError,
    UnsupportedMediaTypeError,
)
from app.core.monitoring import (
    DOCUMENT_PROCESSING_DURATION,
    OCR_FAILURES,
    UPLOAD_FAILURES,
    observe_duration,
)
from app.integrations.supabase.storage import SupabaseStorage
from app.models.enums import DocumentStatus, DocumentType
from app.repositories.document_versions import DocumentVersionRepository
from app.repositories.documents import DocumentRepository
from app.schemas.ai import (
    AICompareRequest,
    AIExplainRequest,
    AIExtractRequest,
    AIProcessRequest,
    AIProcessResult,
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
from app.services.gemini_document_service import DOCX_MIME, GeminiDocumentService
from app.utils.files import (
    extension_for_content_type,
    sanitize_filename,
    validate_content_signature,
)
from app.utils.pagination import build_page
from app.utils.time import utcnow
from app.utils.validators import parse_uuid
from fastapi import UploadFile

logger = logging.getLogger(__name__)


class DocumentService:
    def __init__(
        self,
        db: Any,
        settings: Settings,
        storage: SupabaseStorage | None = None,
    ) -> None:
        self.documents = DocumentRepository(db)
        self.versions = DocumentVersionRepository(db)
        self.settings = settings
        if storage is None:
            raise ValueError("DocumentService requires a storage adapter")
        self.storage = storage

    # ------------------------------------------------------------------
    # Access helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _doc_filename(doc: dict[str, Any]) -> str:
        return str(doc.get("original_filename") or doc.get("file_name") or "document")

    @staticmethod
    def _doc_content_type(doc: dict[str, Any]) -> str:
        return str(doc.get("content_type") or doc.get("mime_type") or "application/octet-stream")

    async def _get_owned(self, user_id: str, document_id: str) -> dict[str, Any]:
        document = await self.documents.find_by_id(document_id)
        if document is None or str(document.get("user_id")) != str(user_id):
            raise NotFoundError("Document not found", "document_not_found")
        return document

    async def _read_content_base64(self, document: dict[str, Any], user_id: str) -> str:
        path = document.get("storage_path")
        if not path:
            raise NotFoundError("The stored document file is missing", "document_file_missing")
        try:
            raw = await self.storage.download(user_id, path)
        except NotFoundError:
            raise
        except Exception as exc:
            logger.warning("Could not read citizen document (%s)", type(exc).__name__)
            raise NotFoundError("The stored document file is missing", "document_file_missing") from exc
        return base64.b64encode(raw).decode("ascii")

    @staticmethod
    async def _read_and_validate(upload_file: UploadFile, settings: Settings) -> tuple[bytes, str, str]:
        content_type = (upload_file.content_type or "").split(";")[0].strip().lower()
        if content_type == "image/jpg":
            content_type = "image/jpeg"
        allowed = {item.lower() for item in settings.allowed_upload_content_types}
        if content_type not in allowed:
            UPLOAD_FAILURES.labels(reason="unsupported_file_type").inc()
            raise UnsupportedMediaTypeError(
                f"Unsupported file type '{content_type or 'unknown'}'. "
                f"Allowed types: {', '.join(sorted(allowed))}",
                "unsupported_file_type",
            )

        max_size = settings.max_upload_size_bytes
        try:
            data = await upload_file.read(max_size + 1)
        finally:
            try:
                await upload_file.close()
            except Exception as exc:  # noqa: BLE001
                logger.debug("Ignored upload_file close error: %s", type(exc).__name__)

        if len(data) > max_size:
            UPLOAD_FAILURES.labels(reason="file_too_large").inc()
            raise PayloadTooLargeError(
                f"File exceeds the maximum allowed size of {max_size} bytes",
                "file_too_large",
            )
        if not data:
            UPLOAD_FAILURES.labels(reason="empty_file").inc()
            raise BadRequestError("Uploaded file is empty", "empty_file")
        if not validate_content_signature(content_type, data[:32]):
            UPLOAD_FAILURES.labels(reason="invalid_file_signature").inc()
            raise UnsupportedMediaTypeError(
                "File content does not match the declared content type",
                "invalid_file_signature",
            )

        extension = extension_for_content_type(content_type)
        original_filename = sanitize_filename(
            upload_file.filename, fallback=f"document{extension}"
        )
        if not original_filename.lower().endswith(extension):
            original_filename = f"{original_filename}{extension}"
        return data, content_type, original_filename

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    async def upload(
        self, user_id: str, upload_file: UploadFile, document_type: DocumentType
    ) -> dict[str, Any]:
        owner = parse_uuid(user_id, "user_id")
        data, content_type, original_filename = await self._read_and_validate(
            upload_file, self.settings
        )
        document_id = str(uuid4())
        now = utcnow()
        document_doc: dict[str, Any] = {
            "id": document_id,
            "user_id": owner,
            "original_filename": original_filename,
            "file_name": original_filename,
            "stored_filename": f"{document_id}{extension_for_content_type(content_type)}",
            "storage_bucket": self.settings.supabase_storage_bucket,
            "storage_path": "",
            "content_type": content_type,
            "size_bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "document_type": document_type.value,
            "status": DocumentStatus.uploaded.value,
            "ai_metadata": None,
            "extracted_data": {},
            "uploaded_at": now,
            "created_at": now,
            "updated_at": now,
        }
        created = await self.documents.create(document_doc)
        try:
            object_path = await self.storage.upload(
                owner, document_id, created["stored_filename"], data, content_type
            )
            updated = await self.documents.update(
                document_id, {"storage_path": object_path}
            )
            await self.versions.create(
                {
                    "user_id": owner,
                    "document_id": document_id,
                    "version_number": 1,
                    "storage_path": object_path,
                    "original_filename": original_filename,
                    "sha256": created["sha256"],
                    "size_bytes": len(data),
                    "content_type": content_type,
                    "change_note": "Initial upload",
                    "created_at": now,
                }
            )
            return updated or created
        except Exception as exc:
            UPLOAD_FAILURES.labels(reason="storage_error").inc()
            try:
                await self.documents.delete(document_id)
            except Exception as cleanup_exc:  # noqa: BLE001
                logger.debug("Cleanup delete skipped: %s", type(cleanup_exc).__name__)
            logger.warning("Document upload failed (%s)", type(exc).__name__)
            raise

    async def replace_document(
        self,
        user_id: str,
        document_id: str,
        upload_file: UploadFile,
        document_type: DocumentType,
        *,
        change_note: str | None = None,
    ) -> dict[str, Any]:
        """Replace a document's file and record the previous object in version history."""
        existing = await self._get_owned(user_id, document_id)
        data, content_type, original_filename = await self._read_and_validate(
            upload_file, self.settings
        )
        owner = str(user_id)
        version_number = await self.versions.next_version_number(document_id)
        stored_filename = f"{uuid4().hex}{extension_for_content_type(content_type)}"
        new_path = self.storage.object_path(owner, document_id, stored_filename)

        if existing.get("storage_path"):
            await self.versions.create(
                {
                    "user_id": owner,
                    "document_id": document_id,
                    "version_number": version_number,
                    "storage_path": existing["storage_path"],
                    "original_filename": self._doc_filename(existing),
                    "sha256": existing.get("sha256", ""),
                    "size_bytes": existing.get("size_bytes") or existing.get("file_size_bytes") or 0,
                    "content_type": self._doc_content_type(existing),
                    "change_note": "Previous version",
                    "created_at": existing.get("created_at") or utcnow(),
                }
            )

        await self.storage.upload(owner, document_id, stored_filename, data, content_type)
        updated = await self.documents.update(
            document_id,
            {
                "original_filename": original_filename,
                "file_name": original_filename,
                "stored_filename": stored_filename,
                "storage_path": new_path,
                "content_type": content_type,
                "size_bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "document_type": document_type.value,
                "status": DocumentStatus.uploaded.value,
                "ai_metadata": None,
                "extracted_data": None,
                "uploaded_at": utcnow(),
                "version_number": version_number + 1,
                "change_note": change_note,
            },
        )
        return updated or existing

    async def list_versions(self, user_id: str, document_id: str) -> list[dict[str, Any]]:
        await self._get_owned(user_id, document_id)
        return await self.versions.list_by_document(user_id, document_id)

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

    async def get_status(self, user_id: str, document_id: str) -> dict[str, Any]:
        doc = await self._get_owned(user_id, document_id)
        return {
            "document_id": doc["id"],
            "status": doc["status"],
            "updated_at": doc["updated_at"],
            "has_ai_metadata": bool(doc.get("ai_metadata")),
        }

    async def compare_documents(
        self,
        user_id: str,
        document_ids: list[str],
        ai_service: AIServiceProtocol,
    ) -> dict[str, Any]:
        if len(document_ids) < 2:
            raise BadRequestError(
                "Provide at least two document IDs to compare", "invalid_compare_request"
            )
        owned_ids: list[str] = []
        for doc_id in document_ids:
            doc = await self._get_owned(user_id, doc_id)
            owned_ids.append(doc["id"])
        result = await ai_service.compare_documents(AICompareRequest(document_ids=owned_ids))
        return result.model_dump(mode="json")

    async def get_download_url(
        self, user_id: str, document_id: str, *, expires_in: int | None = None
    ) -> dict[str, Any]:
        document = await self._get_owned(user_id, document_id)
        url = await self.storage.create_signed_url(
            user_id, document["storage_path"], expires_in=expires_in
        )
        return {
            "document_id": document["id"],
            "fileName": self._doc_filename(document),
            "fileUrl": url,
            "expires_in": expires_in or self.settings.signed_url_expiry_seconds,
        }

    async def delete_document(self, user_id: str, document_id: str) -> None:
        document = await self._get_owned(user_id, document_id)
        versions = await self.versions.list_by_document(user_id, document_id, limit=100)
        paths = {document["storage_path"]} | {v["storage_path"] for v in versions}
        await self.storage.remove(user_id, [p for p in paths if p])
        await self.documents.delete(document_id)

    # ------------------------------------------------------------------
    # AI operations (delegated to 24501A0575 via AIServiceProtocol)
    # ------------------------------------------------------------------
    async def _resolve_and_validate_document(
        self, user_id: str, document_id: str
    ) -> tuple[dict[str, Any], str]:
        document = await self._get_owned(user_id, document_id)
        content_base64 = await self._read_content_base64(document, user_id)
        return document, content_base64

    async def process_document(
        self,
        user_id: str,
        document_id: str,
        ai_service: AIServiceProtocol,
        *,
        language: str = "en",
    ) -> dict[str, Any]:
        with observe_duration(DOCUMENT_PROCESSING_DURATION, operation="process"):
            document, content_base64 = await self._resolve_and_validate_document(
                user_id, document_id
            )
            await self.documents.update(
                document_id, {"status": DocumentStatus.processing.value}
            )
            payload = AIProcessRequest(
                document_id=document["id"],
                filename=self._doc_filename(document),
                content_type=self._doc_content_type(document),
                content_base64=content_base64,
                language=language,
            )
            try:
                if self.settings.gemini_api_key:
                    try:
                        raw_bytes = base64.b64decode(content_base64, validate=True)
                        result = AIProcessResult(
                            **await GeminiDocumentService(self.settings).analyze_document(
                                raw_bytes, payload.filename, payload.content_type
                            )
                        )
                    except AIServiceError as gemini_exc:
                        if payload.content_type == DOCX_MIME:
                            raise
                        logger.warning("Gemini document fallback to existing AI/OCR path (%s)", gemini_exc.error_code)
                        result = await ai_service.process_document(payload)
                else:
                    result = await ai_service.process_document(payload)
            except (AIServiceError, AIServiceTimeoutError) as exc:
                OCR_FAILURES.labels(reason=exc.error_code).inc()
                await self.documents.update(
                    document_id, {"status": DocumentStatus.failed.value}
                )
                raise

            metadata = result.model_dump(mode="json")
            metadata["provider"] = metadata.get("provider") or "ai-service"
            updated = await self.documents.update(
                document_id,
                {
                    "status": DocumentStatus.processed.value,
                    "ai_metadata": metadata,
                    "extracted_data": metadata.get("extracted_data") or {},
                },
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
        with observe_duration(DOCUMENT_PROCESSING_DURATION, operation="qa"):
            document, content_base64 = await self._resolve_and_validate_document(
                user_id, document_id
            )
            result = await ai_service.answer_question(
                AIQuestionRequest(
                    document_id=document["id"],
                    filename=self._doc_filename(document),
                    content_type=self._doc_content_type(document),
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
        with observe_duration(DOCUMENT_PROCESSING_DURATION, operation="summarize"):
            document, content_base64 = await self._resolve_and_validate_document(
                user_id, document_id
            )
            result = await ai_service.summarize(
                AISummarizeRequest(
                    document_id=document["id"],
                    filename=self._doc_filename(document),
                    content_type=self._doc_content_type(document),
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
        with observe_duration(DOCUMENT_PROCESSING_DURATION, operation="explain"):
            document, content_base64 = await self._resolve_and_validate_document(
                user_id, document_id
            )
            result = await ai_service.explain(
                AIExplainRequest(
                    document_id=document["id"],
                    filename=self._doc_filename(document),
                    content_type=self._doc_content_type(document),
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
        with observe_duration(DOCUMENT_PROCESSING_DURATION, operation="extract"):
            document, content_base64 = await self._resolve_and_validate_document(
                user_id, document_id
            )
            result = await ai_service.extract(
                AIExtractRequest(
                    document_id=document["id"],
                    filename=self._doc_filename(document),
                    content_type=self._doc_content_type(document),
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
