"""PostgREST table gateway backed by the Supabase Python SDK.

Repositories use this thin, explicit data-access layer instead of embedding
PostgREST calls. It translates a small, well-defined query language into
Supabase/PostgREST requests, generates UUID primary keys, and exposes RPC for
PostgreSQL transactions (SECURITY DEFINER functions where needed).

Row Level Security remains active on every table; the gateway is not a bypass
mechanism — repositories still enforce ``user_id`` ownership in every query.
"""

from __future__ import annotations

import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from app.core.exceptions import (
    AppError,
    BadRequestError,
    ConflictError,
    DatabaseUnavailableError,
)
from app.core.monitoring import (
    SUPABASE_ERRORS,
    SUPABASE_OPERATION_LATENCY,
    observe_duration,
)
from app.integrations.supabase.client import SupabaseManager
from app.utils.serialization import serialize_record

ASCENDING = 1
DESCENDING = -1


class AsyncQuery:
    """Chainable async query over a Supabase table."""

    def __init__(self, table: SupabaseTable, query: Any) -> None:
        self._table = table
        self._query = query
        self._count: str | None = None
        self._range: tuple[int, int] | None = None

    def select(self, columns: str = "*", *, count: str | None = None) -> AsyncQuery:
        self._query = self._query.select(columns, count=count)
        self._count = count
        return self

    def eq(self, column: str, value: Any) -> AsyncQuery:
        self._query = self._query.eq(column, _scalar(value))
        return self

    def neq(self, column: str, value: Any) -> AsyncQuery:
        self._query = self._query.neq(column, _scalar(value))
        return self

    def in_(self, column: str, values: list[Any]) -> AsyncQuery:
        self._query = self._query.in_(column, [_scalar(v) for v in values])
        return self

    def is_(self, column: str, value: Any) -> AsyncQuery:
        self._query = self._query.is_(column, value)
        return self

    def ilike(self, column: str, pattern: str) -> AsyncQuery:
        self._query = self._query.ilike(column, pattern)
        return self

    def or_(self, filters: str) -> AsyncQuery:
        self._query = self._query.or_(filters)
        return self

    def order(self, column: str, *, desc: bool = False) -> AsyncQuery:
        self._query = self._query.order(self._table._map_field(column), desc=desc)
        return self

    def range(self, start: int, end: int) -> AsyncQuery:
        self._range = (start, end)
        self._query = self._query.range(start, end)
        return self

    async def to_list(self, length: int | None = None) -> list[dict[str, Any]]:
        if length is not None and self._range is None:
            self._query = self._query.limit(length)
        rows = await self.execute()
        return rows[:length] if length is not None else rows

    def apply(self, condition: dict[str, Any]) -> AsyncQuery:
        """Translate a repository filter dict into PostgREST filters."""
        for field_name, value in condition.items():
            if field_name == "$and":
                for clause in value:
                    self.apply(clause)
            elif field_name == "$or":
                clauses = [_or_expression(clause) for clause in value]
                if clauses:
                    self.or_(",".join(clauses))
            elif isinstance(value, dict):
                self._apply_operator(field_name, value)
            else:
                self.eq(field_name, value)
        return self

    def _apply_operator(self, field_name: str, operators: dict[str, Any]) -> None:
        for op, value in operators.items():
            if op == "$regex":
                pattern = _regex_to_like(value, operators.get("$options", ""))
                self.ilike(field_name, pattern)
            elif op == "$eq":
                self.eq(field_name, value)
            elif op == "$ne":
                self.neq(field_name, value)
            elif op == "$in":
                self.in_(field_name, list(value))
            elif op == "$is":
                self.is_(field_name, value)
            elif op in {"$gt", "$gte", "$lt", "$lte"}:
                self._query = getattr(self._query, op[1:])(field_name, _scalar(value))
            elif op == "$options":
                continue
            else:
                raise BadRequestError(f"Unsupported query operator: {op}", "invalid_query")

    async def execute(self) -> list[dict[str, Any]]:
        try:
            with observe_duration(
                SUPABASE_OPERATION_LATENCY, operation="select", table=self._table.name
            ):
                response = await self._query.execute()
        except Exception as exc:
            SUPABASE_ERRORS.labels(operation="select", table=self._table.name).inc()
            raise _translate_db_error(exc) from exc
        return [serialize_record(row) for row in (response.data or [])]

    async def count(self) -> int:
        if self._count is None:
            self.select("id", count="exact")
        try:
            with observe_duration(
                SUPABASE_OPERATION_LATENCY, operation="count", table=self._table.name
            ):
                response = await self._query.execute()
        except Exception as exc:
            SUPABASE_ERRORS.labels(operation="count", table=self._table.name).inc()
            raise _translate_db_error(exc) from exc
        return int(response.count or 0)

    async def first(self) -> dict[str, Any] | None:
        self._query = self._query.limit(1)
        rows = await self.execute()
        return rows[0] if rows else None


_LIVE_TABLE_COLUMNS: dict[str, frozenset[str]] = {
    "user_activity": frozenset({"user_id", "last_seen_at"}),
    "notifications": frozenset({"id", "user_id", "title", "body", "is_read", "created_at"}),
    "checklists": frozenset({"id", "user_id", "scheme_id", "scheme_name", "items", "updated_at"}),
    "applications": frozenset({
        "id", "reference_number", "user_id", "scheme_id", "scheme_name",
        "status", "form_data", "attached_document_ids", "timeline", "submitted_at", "updated_at",
    }),
    "chat_sessions": frozenset({
        "id", "user_id", "title", "language", "scheme_id", "document_id", "created_at", "updated_at",
    }),
    "chat_messages": frozenset({
        "id", "session_id", "user_id", "role", "content", "citations", "created_at",
    }),
    "eligibility_assessments": frozenset({
        "id", "user_id", "input_profile", "matched_schemes", "created_at",
    }),
    "documents": frozenset({
        "id", "user_id", "file_name", "document_type", "mime_type", "file_size_bytes",
        "storage_bucket", "storage_path", "status", "extracted_data", "notes", "uploaded_at", "updated_at",
    }),
    "document_versions": frozenset({
        "id", "document_id", "user_id", "version_number", "storage_path", "extracted_data", "created_at",
    }),
}


_LIVE_COLUMN_ALIASES: dict[str, dict[str, str]] = {
    "documents": {
        "created_at": "uploaded_at",
        "content_type": "mime_type",
        "size_bytes": "file_size_bytes",
    },
    "checklists": {"created_at": "updated_at"},
    "applications": {
        "created_at": "updated_at",
        "application_number": "reference_number",
        "documents": "attached_document_ids",
    },
    "notifications": {"read": "is_read", "message": "body"},
}


class SupabaseTable:
    """Async collection-like facade for a single Supabase table."""

    def __init__(self, manager: SupabaseManager, name: str, owner_id: str | None = None) -> None:
        self._manager = manager
        self.name = name
        self._owner_id = owner_id

    def _map_field(self, field_name: str) -> str:
        return _LIVE_COLUMN_ALIASES.get(self.name, {}).get(field_name, field_name)

    def _translate_query(self, query: dict[str, Any]) -> dict[str, Any]:
        translated: dict[str, Any] = {}
        for k, v in query.items():
            if k in {"$or", "$and"} and isinstance(v, list):
                translated[k] = [self._translate_query(clause) if isinstance(clause, dict) else clause for clause in v]
            else:
                translated[self._map_field(k)] = v
        return translated

    def _filter_columns(self, payload: dict[str, Any]) -> dict[str, Any]:
        aliases = _LIVE_COLUMN_ALIASES.get(self.name, {})
        mapped = {aliases.get(k, k): v for k, v in payload.items()}
        allowed = _LIVE_TABLE_COLUMNS.get(self.name)
        if not allowed:
            return mapped
        return {k: v for k, v in mapped.items() if k in allowed}

    def _client(self) -> Any:
        return self._manager.service_client.table(self.name)

    def _scope(self, query: dict[str, Any]) -> dict[str, Any]:
        translated = self._translate_query(query)
        if self._owner_id is not None and self.name in USER_OWNED_TABLES:
            merged = dict(translated)
            merged["user_id"] = self._owner_id
            return merged
        return translated

    def _query(self) -> AsyncQuery:
        return AsyncQuery(self, self._client())

    async def find_one(
        self, query: dict[str, Any], *args: Any, projection: dict[str, Any] | None = None, **kwargs: Any
    ) -> dict[str, Any] | None:
        q = self._query()
        if projection:
            cols = [k for k, v in projection.items() if v]
            q = q.select(",".join("id" if c == "_id" else c for c in cols) if cols else "*")
        else:
            q = q.select("*")
        return await q.apply(self._scope(query)).first()

    def find(self, query: dict[str, Any], *args: Any, **kwargs: Any) -> AsyncQuery:
        return self._query().select("*").apply(self._scope(query))

    async def count_documents(self, query: dict[str, Any], **kwargs: Any) -> int:
        # The activity table is keyed by user_id and intentionally has no id
        # column. Select its real key for PostgREST's exact-count response.
        count_column = "user_id" if self.name == "user_activity" else "id"
        return await self._query().select(count_column, count="exact").apply(self._scope(query)).count()

    async def insert_one(self, document: dict[str, Any]) -> Any:
        doc = self._filter_columns(_prepare_document(document))
        try:
            with observe_duration(SUPABASE_OPERATION_LATENCY, operation="insert", table=self.name):
                response = await self._client().insert(doc).execute()
        except Exception as exc:
            SUPABASE_ERRORS.labels(operation="insert", table=self.name).inc()
            raise _translate_db_error(exc) from exc
        rows = serialize_record(response.data or [])
        return _WriteResult(rows[0] if rows else doc)

    async def upsert_one(self, document: dict[str, Any], *, on_conflict: str) -> Any:
        """Insert or update one row using an explicit conflict column."""
        payload = self._filter_columns(_prepare_document(document))
        if on_conflict not in _LIVE_TABLE_COLUMNS.get(self.name, frozenset()):
            raise BadRequestError("Invalid upsert conflict column", "invalid_query")
        try:
            with observe_duration(SUPABASE_OPERATION_LATENCY, operation="upsert", table=self.name):
                response = await self._client().upsert(payload, on_conflict=on_conflict).execute()
        except Exception as exc:
            SUPABASE_ERRORS.labels(operation="upsert", table=self.name).inc()
            raise _translate_db_error(exc) from exc
        rows = serialize_record(response.data or [])
        return _WriteResult(rows[0] if rows else payload)

    async def insert_many(self, documents: list[dict[str, Any]]) -> Any:
        payload = [self._filter_columns(_prepare_document(doc)) for doc in documents]
        if not payload:
            return _WriteResult([])
        try:
            with observe_duration(SUPABASE_OPERATION_LATENCY, operation="insert_many", table=self.name):
                response = await self._client().insert(payload).execute()
        except Exception as exc:
            SUPABASE_ERRORS.labels(operation="insert_many", table=self.name).inc()
            raise _translate_db_error(exc) from exc
        return _WriteResult(serialize_record(response.data or []))

    async def update_one(
        self, query: dict[str, Any], update: dict[str, Any], *args: Any, **kwargs: Any
    ) -> Any:
        payload = self._filter_columns(_extract_set(update))
        scope = self._scope(query)
        ids = await self._matching_ids(scope, limit=1)
        if not ids:
            return _WriteResult(matched_count=0)
        try:
            with observe_duration(SUPABASE_OPERATION_LATENCY, operation="update", table=self.name):
                response = await self._client().update(payload).in_("id", ids).execute()
        except Exception as exc:
            SUPABASE_ERRORS.labels(operation="update", table=self.name).inc()
            raise _translate_db_error(exc) from exc
        return _WriteResult(matched_count=len(response.data or []))

    async def update_many(
        self, query: dict[str, Any], update: dict[str, Any], *args: Any, **kwargs: Any
    ) -> Any:
        payload = self._filter_columns(_extract_set(update))
        scope = self._scope(query)
        # PostgREST requires an explicit filter; fetch matching IDs first.
        ids = await self._matching_ids(scope)
        if not ids:
            return _WriteResult(matched_count=0)
        try:
            with observe_duration(SUPABASE_OPERATION_LATENCY, operation="update_many", table=self.name):
                response = await self._client().update(payload).in_("id", ids).execute()
        except Exception as exc:
            SUPABASE_ERRORS.labels(operation="update_many", table=self.name).inc()
            raise _translate_db_error(exc) from exc
        return _WriteResult(matched_count=len(response.data or []))

    async def delete_one(self, query: dict[str, Any], *args: Any, **kwargs: Any) -> Any:
        ids = await self._matching_ids(self._scope(query), limit=1)
        if not ids:
            return _WriteResult(deleted_count=0)
        try:
            with observe_duration(SUPABASE_OPERATION_LATENCY, operation="delete", table=self.name):
                response = await self._client().delete().in_("id", ids).execute()
        except Exception as exc:
            SUPABASE_ERRORS.labels(operation="delete", table=self.name).inc()
            raise _translate_db_error(exc) from exc
        return _WriteResult(deleted_count=len(response.data or []))

    async def delete_many(self, query: dict[str, Any], *args: Any, **kwargs: Any) -> Any:
        ids = await self._matching_ids(self._scope(query))
        if not ids:
            return _WriteResult(deleted_count=0)
        try:
            with observe_duration(SUPABASE_OPERATION_LATENCY, operation="delete_many", table=self.name):
                response = await self._client().delete().in_("id", ids).execute()
        except Exception as exc:
            SUPABASE_ERRORS.labels(operation="delete_many", table=self.name).inc()
            raise _translate_db_error(exc) from exc
        return _WriteResult(deleted_count=len(response.data or []))

    async def find_one_and_update(
        self, query: dict[str, Any], update: dict[str, Any], *args: Any, **kwargs: Any
    ) -> dict[str, Any] | None:
        ids = await self._matching_ids(self._scope(query), limit=1)
        if not ids:
            return None
        payload = _extract_set(update)
        try:
            with observe_duration(SUPABASE_OPERATION_LATENCY, operation="find_one_and_update", table=self.name):
                response = await self._client().update(payload).in_("id", ids).execute()
        except Exception as exc:
            SUPABASE_ERRORS.labels(operation="find_one_and_update", table=self.name).inc()
            raise _translate_db_error(exc) from exc
        rows = serialize_record(response.data or [])
        return rows[0] if rows else None

    async def create_index(self, keys: Any, **kwargs: Any) -> None:
        # Indexes and constraints are owned by the Supabase SQL migrations.
        return None

    async def drop(self) -> None:
        raise DatabaseUnavailableError("Dropping tables is not permitted")

    async def _matching_ids(self, query: dict[str, Any], *, limit: int | None = None) -> list[str]:
        q = self._query().select("id").apply(query)
        if limit is not None:
            q._query = q._query.limit(limit)
        rows = await q.execute()
        return [str(row["id"]) for row in rows]


class _WriteResult:
    def __init__(
        self,
        inserted: Any = None,
        *,
        matched_count: int = 0,
        deleted_count: int = 0,
    ) -> None:
        self.inserted_id = None
        self.inserted_ids: list[Any] = []
        self.matched_count = matched_count
        self.modified_count = matched_count
        self.deleted_count = deleted_count
        if isinstance(inserted, list):
            self.inserted_ids = [item.get("id") for item in inserted if isinstance(item, dict)]
            if self.inserted_ids:
                self.inserted_id = self.inserted_ids[0]
        elif isinstance(inserted, dict):
            self.inserted_id = inserted.get("id")
            self.inserted_ids = [self.inserted_id] if self.inserted_id else []


USER_OWNED_TABLES = frozenset(
    {
        "documents",
        "applications",
        "eligibility_assessments",
        "chat_sessions",
        "chat_messages",
        "document_checklists",
        "notifications",
        "application_history",
        "document_versions",
    }
)


def _scalar(value: Any) -> Any:
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, datetime):
        dt = value if value.tzinfo else value.replace(tzinfo=UTC)
        return dt.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    return value


def _to_json_value(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _to_json_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_json_value(v) for v in value]
    return _scalar(value)


def _prepare_document(document: dict[str, Any]) -> dict[str, Any]:
    doc = dict(document)
    _id = doc.pop("_id", None)
    if "id" not in doc or not doc["id"]:
        doc["id"] = str(_id) if _id is not None else str(uuid4())
    else:
        doc["id"] = str(doc["id"])
    return {key: _to_json_value(value) for key, value in doc.items()}


def _extract_set(update: dict[str, Any]) -> dict[str, Any]:
    if "$set" in update:
        payload = dict(update["$set"])
    else:
        payload = {k: v for k, v in update.items() if not k.startswith("$")}
    return {key: _to_json_value(value) for key, value in payload.items()}


def _postgrest_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_").replace(",", "\\,")


def _regex_to_like(pattern: str, options: str) -> str:
    """Convert simple anchored/case-insensitive regex filters to ilike patterns."""
    anchored_start = pattern.startswith("^")
    anchored_end = pattern.endswith("$")
    body = pattern[int(anchored_start) : len(pattern) - int(anchored_end)]
    # Undo re.escape() escapes so literal text becomes human-readable.
    body = re.sub(r"\\(.)", r"\1", body)
    escaped = _postgrest_escape(body)
    if anchored_start and anchored_end:
        return escaped
    prefix = "" if anchored_start else "%"
    suffix = "" if anchored_end else "%"
    return f"{prefix}{escaped}{suffix}"


def _or_expression(clause: dict[str, Any]) -> str:
    parts: list[str] = []
    for field_name, value in clause.items():
        if isinstance(value, dict) and "$regex" in value:
            pattern = _regex_to_like(value["$regex"], value.get("$options", ""))
            parts.append(f"{field_name}.ilike.{pattern}")
        elif isinstance(value, dict) and "$in" in value:
            parts.append(f"{field_name}.in.({','.join(_postgrest_escape(str(v)) for v in value['$in'])})")
        elif isinstance(value, dict) and "$eq" in value:
            parts.append(f"{field_name}.eq.{_postgrest_escape(str(_scalar(value['$eq'])))}")
        elif value is None:
            parts.append(f"{field_name}.is.null")
        else:
            parts.append(f"{field_name}.eq.{_postgrest_escape(str(_scalar(value)))}")
    return ",".join(parts)


def _translate_db_error(exc: Exception) -> Exception:
    name = exc.__class__.__name__
    message = str(exc).lower()
    if (
        ("duplicate" in message or "unique" in message or name == "PostgRESTAPIError")
        and ("duplicate" in message or "unique" in message or "409" in message)
    ):
        return ConflictError("A record with these details already exists", "duplicate_record")
    if "foreign key" in message or ("violates" in message and "constraint" in message):
        return BadRequestError("Referenced record does not exist", "invalid_reference")
    if "pgrst205" in message or "could not find the table" in message:
        return AppError(
            "Required database table is missing. Apply pending Supabase migrations.",
            error_code="database_table_missing",
            status_code=503,
        )
    if "pgrst204" in message or "could not find the" in message and "column" in message:
        return AppError(
            "Database schema mismatch detected.",
            error_code="database_schema_mismatch",
            status_code=500,
        )
    if "42501" in message or "permission denied" in message:
        return AppError(
            "Database permission denied.",
            error_code="database_permission_denied",
            status_code=403,
        )
    if "22p02" in message or "invalid input syntax" in message:
        return BadRequestError("Invalid input format for database query", "invalid_database_input")
    if "23502" in message or "null value in column" in message:
        return BadRequestError("Missing required database field", "missing_required_field")
    if "23514" in message or "check constraint" in message:
        return BadRequestError("Database constraint validation failed", "constraint_violation")
    if "timeout" in message or "timed out" in message:
        return AppError(
            "Database request timed out. Please try again.",
            error_code="database_timeout",
            status_code=504,
        )
    if name == "PostgRESTAPIError" and "400" in message:
        return BadRequestError("Invalid database request", "invalid_database_request")
    return DatabaseUnavailableError("Database connection failed. Please try again later.")


class SupabaseGateway:
    """Database facade handed to repositories via the FastAPI ``get_db`` dependency."""

    def __init__(self, manager: SupabaseManager, *, owner_id: str | None = None) -> None:
        self.manager = manager
        self.owner_id = owner_id

    def __getitem__(self, table_name: str) -> SupabaseTable:
        if table_name not in ALLOWED_TABLES:
            raise BadRequestError("Invalid table", "invalid_table")
        resolved_table = TABLE_ALIASES.get(table_name, table_name)
        return SupabaseTable(self.manager, resolved_table, owner_id=self.owner_id)

    def scoped(self, owner_id: str) -> SupabaseGateway:
        """Return a gateway that forces ``user_id = owner_id`` on owned tables."""
        return SupabaseGateway(self.manager, owner_id=str(owner_id))

    async def rpc(self, function_name: str, params: dict[str, Any] | None = None) -> Any:
        try:
            return await self.manager.service_client.rpc(function_name, params or {}).execute()
        except Exception as exc:
            raise _translate_db_error(exc) from exc

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[Any]:
        """Open a direct PostgreSQL transaction when a DSN is configured.

        Falls back to an RPC-based transaction when only PostgREST is available;
        callers must use atomic RPC functions (see reference_schema.sql) for
        multi-statement operations in PostgREST-only deployments.
        """
        dsn = self.manager.settings.supabase_db_connection_string
        if not dsn:
            yield self
            return
        import psycopg

        async with await psycopg.AsyncConnection.connect(dsn) as conn, conn.transaction():
            yield conn


TABLE_ALIASES: dict[str, str] = {
    "users": "profiles",
    "document_checklists": "checklists",
}

ALLOWED_TABLES = frozenset(
    {
        "users",
        "user_activity",
        "profiles",
        "documents",
        "document_versions",
        "schemes",
        "applications",
        "application_history",
        "eligibility_assessments",
        "chat_sessions",
        "chat_messages",
        "document_checklists",
        "checklists",
        "notifications",
        "auth_otps",
        "rate_limit_buckets",
        "user_preferences",
        "form_extractions",
        "ai_usage_logs",
        "monitoring_alerts",
        "admin_audit_logs",
    }
)
