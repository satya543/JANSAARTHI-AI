"""Private Supabase Storage adapter for citizen identity documents.

Objects are always stored under ``{user_id}/{document_id}/{filename}`` in a
private bucket. Every operation validates that the object path belongs to the
authenticated user before calling Supabase Storage; RLS storage policies
provide an independent second layer of protection.
"""

from __future__ import annotations

import logging
import mimetypes
from typing import Any

from app.core.config import Settings
from app.core.monitoring import UPLOAD_FAILURES
from app.core.exceptions import (
    BadRequestError,
    NotFoundError,
    PayloadTooLargeError,
    UnsupportedMediaTypeError,
)
from app.integrations.supabase.client import SupabaseManager
from app.utils.files import extension_for_content_type, sanitize_filename
from app.utils.validators import parse_uuid

logger = logging.getLogger(__name__)


class SupabaseStorage:
    """Adapter over ``supabase.storage.from_(bucket)`` with ownership checks."""

    def __init__(self, manager: SupabaseManager, settings: Settings | None = None) -> None:
        self.manager = manager or SupabaseManager(settings)
        self.settings = settings or manager.settings

    @property
    def bucket(self) -> str:
        return self.settings.supabase_storage_bucket

    def _storage(self) -> Any:
        return self.manager.service_client.storage.from_(self.bucket)

    @staticmethod
    def object_path(user_id: str, document_id: str, filename: str) -> str:
        owner = str(parse_uuid(user_id, "user_id"))
        doc = str(parse_uuid(document_id, "document_id"))
        safe_name = sanitize_filename(filename, fallback="document")
        return f"{owner}/{doc}/{safe_name}"

    def assert_owner(self, user_id: str, object_path: str) -> None:
        owner = str(parse_uuid(user_id, "user_id"))
        if not object_path or not object_path.startswith(f"{owner}/") or ".." in object_path:
            raise NotFoundError("Document not found", "document_not_found")

    def validate(self, data: bytes, content_type: str) -> None:
        allowed = {item.lower() for item in self.settings.allowed_upload_content_types}
        if content_type not in allowed:
            raise UnsupportedMediaTypeError(
                f"Unsupported file type '{content_type or 'unknown'}'. "
                f"Allowed types: {', '.join(sorted(allowed))}",
                "unsupported_file_type",
            )
        if len(data) > self.settings.max_upload_size_bytes:
            raise PayloadTooLargeError(
                f"File exceeds the maximum allowed size of {self.settings.max_upload_size_bytes} bytes",
                "file_too_large",
            )
        if not data:
            raise BadRequestError("Uploaded file is empty", "empty_file")

    async def upload(
        self,
        user_id: str,
        document_id: str,
        filename: str,
        data: bytes,
        content_type: str,
    ) -> str:
        """Upload a private object and return its storage path."""
        self.validate(data, content_type)
        object_path = self.object_path(user_id, document_id, filename)
        self.assert_owner(user_id, object_path)
        options: dict[str, Any] = {
            "upsert": False,
            "contentType": content_type,
            "cacheControl": "3600",
        }
        try:
            await self._storage().upload(object_path, data, options)
        except Exception as exc:  # noqa: BLE001 - never log file bytes/PII
            UPLOAD_FAILURES.labels(reason="storage_upload_failed").inc()
            logger.warning("Supabase Storage upload failed (%s)", type(exc).__name__)
            raise BadRequestError("Could not store the uploaded document", "storage_upload_failed") from exc
        return object_path

    async def download(self, user_id: str, object_path: str) -> bytes:
        self.assert_owner(user_id, object_path)
        try:
            return await self._storage().download(object_path)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Supabase Storage download failed (%s)", type(exc).__name__)
            raise NotFoundError("The stored document file is missing", "document_file_missing") from exc

    async def create_signed_url(
        self, user_id: str, object_path: str, *, expires_in: int | None = None
    ) -> str:
        """Return a short-lived, private signed URL for the owning citizen."""
        self.assert_owner(user_id, object_path)
        ttl = expires_in or self.settings.signed_url_expiry_seconds
        try:
            result = await self._storage().create_signed_url(object_path, ttl)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Supabase Storage signed URL failed (%s)", type(exc).__name__)
            raise NotFoundError("The stored document file is missing", "document_file_missing") from exc
        signed = result.get("signedURL") or result.get("signed_url") if isinstance(result, dict) else None
        if not signed:
            raise NotFoundError("The stored document file is missing", "document_file_missing")
        return str(signed)

    async def remove(self, user_id: str, object_paths: list[str]) -> None:
        checked = []
        for path in object_paths:
            self.assert_owner(user_id, path)
            checked.append(path)
        if not checked:
            return
        try:
            await self._storage().remove(checked)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Supabase Storage removal failed (%s)", type(exc).__name__)

    async def ensure_bucket(self) -> None:
        """Ensure the private document bucket exists (idempotent)."""
        try:
            buckets = await self.manager.service_client.storage.list_buckets()
            if any(getattr(bucket, "id", None) == self.bucket or (isinstance(bucket, dict) and bucket.get("id") == self.bucket) for bucket in buckets):
                return
            await self.manager.service_client.storage.create_bucket(
                self.bucket,
                options={
                    "public": False,
                    "file_size_limit": self.settings.max_upload_size_bytes,
                    "allowed_mime_types": sorted(
                        {m.lower() for m in self.settings.allowed_upload_content_types}
                    ),
                },
            )
            logger.info("Created private Supabase Storage bucket '%s'", self.bucket)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Could not verify/create storage bucket (%s)", type(exc).__name__)

    @staticmethod
    def guess_content_type(filename: str) -> str:
        guessed, _ = mimetypes.guess_type(filename)
        if guessed == "image/jpg":
            return "image/jpeg"
        return guessed or extension_for_content_type("application/pdf")
