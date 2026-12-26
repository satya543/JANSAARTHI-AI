"""In-memory Supabase test doubles (database gateway, Auth, private Storage).

These fakes keep unit/integration tests fast and offline while exercising the
exact same JWT verification, ownership checks, validation, and UUID semantics
as production Supabase. They are NOT a substitute for live Supabase smoke tests.
"""

from __future__ import annotations

import copy
import re
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import jwt
from app.core.config import Settings
from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    NotFoundError,
    PayloadTooLargeError,
    UnauthorizedError,
    UnsupportedMediaTypeError,
)
from app.integrations.supabase.auth import SupabaseAuthAdapter, SupabaseAuthResult
from app.utils.files import sanitize_filename
from app.utils.serialization import serialize_record
from app.utils.validators import parse_uuid


class _WriteResult:
    def __init__(
        self,
        inserted: Any = None,
        *,
        matched_count: int = 0,
        deleted_count: int = 0,
    ) -> None:
        self.inserted_id = None
        self.inserted_ids: list[str] = []
        self.matched_count = matched_count
        self.modified_count = matched_count
        self.deleted_count = deleted_count
        if isinstance(inserted, list):
            self.inserted_ids = [item.get("id") for item in inserted if isinstance(item, dict)]
            self.inserted_id = self.inserted_ids[0] if self.inserted_ids else None
        elif isinstance(inserted, dict):
            self.inserted_id = inserted.get("id")
            self.inserted_ids = [self.inserted_id] if self.inserted_id else []


def _norm(value: Any) -> Any:
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=UTC)
    return value


def _match_field(doc_val: Any, cond: Any) -> bool:
    if isinstance(cond, dict):
        for op, expected in cond.items():
            if op == "$options":
                continue
            if op == "$regex":
                flags = re.IGNORECASE if "i" in str(cond.get("$options", "")) else 0
                if isinstance(doc_val, list):
                    if not any(re.search(expected, str(item), flags) for item in doc_val):
                        return False
                elif not re.search(expected, str(doc_val or ""), flags):
                    return False
            elif op == "$eq":
                if _norm(doc_val) != _norm(expected):
                    return False
            elif op == "$ne":
                if _norm(doc_val) == _norm(expected):
                    return False
            elif op == "$in":
                if _norm(doc_val) not in {_norm(v) for v in expected}:
                    return False
            elif op == "$is":
                if (doc_val is None) != (expected is None):
                    return False
            elif op in {"$gt", "$gte", "$lt", "$lte"}:
                if doc_val is None:
                    return False
                lhs, rhs = _norm(doc_val), _norm(expected)
                if op == "$gt" and not (lhs > rhs):
                    return False
                if op == "$gte" and not (lhs >= rhs):
                    return False
                if op == "$lt" and not (lhs < rhs):
                    return False
                if op == "$lte" and not (lhs <= rhs):
                    return False
        return True
    return _norm(doc_val) == _norm(cond)


def _matches(doc: dict[str, Any], query: dict[str, Any]) -> bool:
    for key, val in query.items():
        if key == "$and":
            if not all(_matches(doc, clause) for clause in val):
                return False
        elif key == "$or":
            if not any(_matches(doc, clause) for clause in val):
                return False
        else:
            lookup_key = "id" if key == "_id" else key
            if not _match_field(doc.get(lookup_key), val):
                return False
    return True


def _prepare(doc: dict[str, Any]) -> dict[str, Any]:
    copied = copy.deepcopy(doc)
    _id = copied.pop("_id", None)
    if not copied.get("id"):
        copied["id"] = str(_id) if _id is not None else str(uuid4())
    else:
        copied["id"] = str(copied["id"])
    return {k: (_norm(v) if not isinstance(v, (dict, list)) else v) for k, v in copied.items()}


class FakeQuery:
    def __init__(self, rows: list[dict[str, Any]]) -> None:
        self._rows = list(rows)
        self._sorts: list[tuple[str, bool]] = []
        self._skip = 0
        self._limit: int | None = None

    def order(self, column: str, *, desc: bool = False) -> FakeQuery:
        self._sorts.append((column, desc))
        return self

    def range(self, start: int, end: int) -> FakeQuery:
        self._skip = max(0, start)
        self._limit = max(0, end - start + 1)
        return self

    async def execute(self) -> list[dict[str, Any]]:
        rows = list(self._rows)
        for column, desc in reversed(self._sorts):
            rows.sort(
                key=lambda r: (
                    r.get(column) is None,
                    str(_norm(r.get(column))) if isinstance(r.get(column), UUID) else (
                        _norm(r.get(column)) if r.get(column) is not None else ""
                    ),
                ),
                reverse=desc,
            )
        if self._skip:
            rows = rows[self._skip :]
        if self._limit is not None:
            rows = rows[: self._limit]
        return [serialize_record(copy.deepcopy(r)) for r in rows]

    async def to_list(self, length: int | None = None) -> list[dict[str, Any]]:
        rows = await self.execute()
        return rows[:length] if length is not None else rows


class FakeSupabaseTable:
    def __init__(self, rows: list[dict[str, Any]]) -> None:
        self._rows = rows

    async def find_one(
        self, query: dict[str, Any], *args: Any, projection: dict[str, Any] | None = None, **kwargs: Any
    ) -> dict[str, Any] | None:
        for row in self._rows:
            if _matches(row, query):
                result = serialize_record(copy.deepcopy(row))
                if projection:
                    keys = {("id" if k == "_id" else k) for k, v in projection.items() if v}
                    keys.add("id")
                    return {k: v for k, v in result.items() if k in keys}
                return result
        return None

    def find(self, query: dict[str, Any], *args: Any, **kwargs: Any) -> FakeQuery:
        return FakeQuery([r for r in self._rows if _matches(r, query)])

    async def count_documents(self, query: dict[str, Any], **kwargs: Any) -> int:
        return sum(1 for r in self._rows if _matches(r, query))

    async def insert_one(self, document: dict[str, Any]) -> _WriteResult:
        prepared = _prepare(document)
        self._rows.append(prepared)
        return _WriteResult(prepared)

    async def insert_many(self, documents: list[dict[str, Any]]) -> _WriteResult:
        prepared = [_prepare(d) for d in documents]
        self._rows.extend(prepared)
        return _WriteResult(prepared)

    async def update_one(
        self, query: dict[str, Any], update: dict[str, Any], *args: Any, **kwargs: Any
    ) -> _WriteResult:
        payload = update.get("$set", update)
        for row in self._rows:
            if _matches(row, query):
                for key, value in payload.items():
                    row[key] = _norm(copy.deepcopy(value))
                return _WriteResult(matched_count=1)
        return _WriteResult(matched_count=0)

    async def update_many(
        self, query: dict[str, Any], update: dict[str, Any], *args: Any, **kwargs: Any
    ) -> _WriteResult:
        payload = update.get("$set", update)
        count = 0
        for row in self._rows:
            if _matches(row, query):
                for key, value in payload.items():
                    row[key] = _norm(copy.deepcopy(value))
                count += 1
        return _WriteResult(matched_count=count)

    async def delete_one(self, query: dict[str, Any], *args: Any, **kwargs: Any) -> _WriteResult:
        for index, row in enumerate(self._rows):
            if _matches(row, query):
                del self._rows[index]
                return _WriteResult(deleted_count=1)
        return _WriteResult(deleted_count=0)

    async def delete_many(self, query: dict[str, Any], *args: Any, **kwargs: Any) -> _WriteResult:
        before = len(self._rows)
        self._rows[:] = [r for r in self._rows if not _matches(r, query)]
        return _WriteResult(deleted_count=before - len(self._rows))


class FakeSupabaseDatabase:
    def __init__(self, name: str = "jansaarthi_test") -> None:
        self.name = name
        self._tables: dict[str, list[dict[str, Any]]] = {}

    def __getitem__(self, table_name: str) -> FakeSupabaseTable:
        return FakeSupabaseTable(self._tables.setdefault(table_name, []))


def mint_supabase_jwt(
    user_id: str,
    settings: Settings,
    *,
    email: str = "citizen@example.com",
    expires_delta: timedelta | None = None,
    issuer: str | None = None,
    role: str = "authenticated",
) -> tuple[str, int]:
    """Mint a test HS256 JWT matching Supabase Auth's claim format."""
    delta = expires_delta if expires_delta is not None else timedelta(minutes=30)
    now = datetime.now(UTC)
    exp = now + delta
    iss = issuer or f"{(settings.supabase_url or 'https://test.supabase.co').rstrip('/')}/auth/v1"
    payload = {
        "sub": str(user_id),
        "email": email,
        "aud": "authenticated",
        "role": role,
        "iss": iss,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    token = jwt.encode(payload, settings.supabase_jwt_secret, algorithm="HS256")
    return token, max(0, int(delta.total_seconds()))


class FakeSupabaseAuthAdapter(SupabaseAuthAdapter):
    """In-memory Supabase Auth adapter reusing real JWT verification."""

    def __init__(self, settings: Settings) -> None:
        super().__init__(settings)
        self._accounts: dict[str, dict[str, Any]] = {}
        self.revoked_tokens: set[str] = set()

    async def sign_up(
        self,
        email: str,
        password: str,
        *,
        metadata: dict[str, Any] | None = None,
    ) -> SupabaseAuthResult:
        normalized = email.strip().lower()
        if normalized in self._accounts:
            raise ConflictError(
                "An account with this email already exists", "email_already_registered"
            )
        user_id = str(uuid4())
        self._accounts[normalized] = {
            "user_id": user_id,
            "email": normalized,
            "password": password,
            "metadata": dict(metadata or {}),
        }
        token, expires_in = mint_supabase_jwt(user_id, self.settings, email=normalized)
        return SupabaseAuthResult(
            access_token=token,
            expires_in=expires_in,
            user_id=user_id,
            email=normalized,
            user_metadata=dict(metadata or {}),
        )

    async def sign_in(self, email: str, password: str) -> SupabaseAuthResult:
        normalized = email.strip().lower()
        account = self._accounts.get(normalized)
        if not account or account["password"] != password:
            raise UnauthorizedError("Invalid email or password", "invalid_credentials")
        token, expires_in = mint_supabase_jwt(
            account["user_id"], self.settings, email=normalized
        )
        return SupabaseAuthResult(
            access_token=token,
            expires_in=expires_in,
            user_id=account["user_id"],
            email=normalized,
            user_metadata=dict(account["metadata"]),
        )

    async def sign_out(self, access_token: str) -> None:
        self.revoked_tokens.add(access_token)

    async def reset_password(self, email: str, new_password: str) -> None:
        normalized = email.strip().lower()
        if normalized in self.accounts:
            self.accounts[normalized]["password"] = new_password

    async def create_and_confirm_user_via_admin(
        self,
        email: str,
        password: str,
        *,
        metadata: dict[str, Any] | None = None,
    ) -> SupabaseAuthResult:
        return await self.sign_up(email, password, metadata=metadata)

    def verify_access_token(self, token: str) -> dict[str, Any]:
        if token in self.revoked_tokens:
            raise UnauthorizedError("Session has been logged out", "invalid_token")
        return super().verify_access_token(token)


class FakeSupabaseStorage:
    """In-memory private Supabase Storage adapter with real ownership checks."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.bucket = settings.supabase_storage_bucket
        self.objects: dict[str, tuple[bytes, str]] = {}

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
                f"Unsupported file type '{content_type or 'unknown'}'",
                "unsupported_file_type",
            )
        if len(data) > self.settings.max_upload_size_bytes:
            raise PayloadTooLargeError(
                f"File exceeds {self.settings.max_upload_size_bytes} bytes",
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
        self.validate(data, content_type)
        path = self.object_path(user_id, document_id, filename)
        self.assert_owner(user_id, path)
        self.objects[path] = (data, content_type)
        return path

    async def download(self, user_id: str, object_path: str) -> bytes:
        self.assert_owner(user_id, object_path)
        item = self.objects.get(object_path)
        if item is None:
            raise NotFoundError("The stored document file is missing", "document_file_missing")
        return item[0]

    async def create_signed_url(
        self, user_id: str, object_path: str, *, expires_in: int | None = None
    ) -> str:
        self.assert_owner(user_id, object_path)
        if object_path not in self.objects:
            raise NotFoundError("The stored document file is missing", "document_file_missing")
        ttl = expires_in or self.settings.signed_url_expiry_seconds
        base = (self.settings.supabase_url or "https://test.supabase.co").rstrip("/")
        return f"{base}/storage/v1/object/sign/{self.bucket}/{object_path}?token=fake&expires={ttl}"

    async def remove(self, user_id: str, object_paths: list[str]) -> None:
        for path in object_paths:
            self.assert_owner(user_id, path)
            self.objects.pop(path, None)

    async def ensure_bucket(self) -> None:
        return None
