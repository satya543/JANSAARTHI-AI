"""Supabase pgvector (`halfvec(1024)`, cosine similarity) repository adapter.

IMPORTANT:
- Does NOT create a separate vector database.
- Does NOT create SQL migrations (owned by Laptop 1 / 24501A0580).
- Prevents duplicate embeddings using `(entity_id, content_hash, embedding_model, embedding_dim)`.
- Includes `InMemoryPgVectorMirror` implementing the exact same contract for offline/mocked tests.
"""

from __future__ import annotations

import math
from typing import Any, Protocol

import httpx

from jansaarthi_ai.config import AIConfig, get_ai_config
from jansaarthi_ai.schemas import (
    EmbeddingRecord,
    LanguageCode,
    SearchMatch,
)


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two equal-length vectors."""
    if len(a) != len(b):
        raise ValueError(f"Vector dimension mismatch: {len(a)} vs {len(b)}.")
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def format_halfvec_literal(vector: list[float]) -> str:
    """Format a 1024-dim float list as a pgvector `halfvec(1024)` literal string."""
    return "[" + ",".join(f"{v:.6f}" for v in vector) + "]"


class VectorStoreProtocol(Protocol):
    """Shared contract implemented by both SupabasePgVectorStore and InMemoryPgVectorMirror."""

    def has_embedding(
        self,
        entity_type: str,
        entity_id: str,
        content_hash: str,
        embedding_model: str,
        embedding_dim: int = 1024,
    ) -> bool: ...

    def upsert_embeddings(self, records: list[EmbeddingRecord]) -> int: ...

    def search_document_chunks(
        self,
        query_embedding: list[float],
        top_k: int = 12,
        document_id: str | None = None,
        scheme_id: str | None = None,
    ) -> list[SearchMatch]: ...

    def search_schemes(
        self,
        query_embedding: list[float],
        top_k: int = 10,
    ) -> list[SearchMatch]: ...

    def fetch_schemes(self) -> list[dict[str, Any]]: ...

    def count(self) -> int: ...


class InMemoryPgVectorMirror:
    """Exact cosine-similarity in-memory mirror of Supabase `halfvec(1024)` storage."""

    def __init__(self, expected_dim: int = 1024) -> None:
        self.expected_dim = expected_dim
        self._records: dict[tuple[str, str], EmbeddingRecord] = {}
        self._schemes: dict[str, dict[str, Any]] = {}

    def register_scheme(self, scheme_doc: dict[str, Any]) -> None:
        scheme_id = str(scheme_doc.get("scheme_id") or scheme_doc.get("id") or scheme_doc.get("code"))
        self._schemes[scheme_id] = dict(scheme_doc)

    def fetch_schemes(self) -> list[dict[str, Any]]:
        return list(self._schemes.values())

    def has_embedding(
        self,
        entity_type: str,
        entity_id: str,
        content_hash: str,
        embedding_model: str,
        embedding_dim: int = 1024,
    ) -> bool:
        existing = self._records.get((entity_type, entity_id))
        if existing is None:
            return False
        return (
            existing.content_hash == content_hash
            and existing.embedding_model == embedding_model
            and existing.embedding_dim == embedding_dim
        )

    def upsert_embeddings(self, records: list[EmbeddingRecord]) -> int:
        inserted = 0
        for rec in records:
            if len(rec.embedding) != self.expected_dim:
                raise ValueError(
                    f"Embedding dimension must be {self.expected_dim}, got {len(rec.embedding)}."
                )
            if self.has_embedding(
                entity_type=rec.entity_type,
                entity_id=rec.entity_id,
                content_hash=rec.content_hash,
                embedding_model=rec.embedding_model,
                embedding_dim=rec.embedding_dim,
            ):
                continue  # Prevent duplicate embeddings
            self._records[(rec.entity_type, rec.entity_id)] = rec
            inserted += 1
        return inserted

    def search_document_chunks(
        self,
        query_embedding: list[float],
        top_k: int = 12,
        document_id: str | None = None,
        scheme_id: str | None = None,
    ) -> list[SearchMatch]:
        if len(query_embedding) != self.expected_dim:
            raise ValueError(
                f"Query embedding dimension must be {self.expected_dim}, got {len(query_embedding)}."
            )
        scored: list[SearchMatch] = []
        for (entity_type, _), rec in self._records.items():
            if entity_type != "document_chunk":
                continue
            if document_id and rec.parent_id != document_id:
                continue
            if scheme_id and rec.metadata.get("scheme_id") != scheme_id:
                continue
            sim = cosine_similarity(query_embedding, rec.embedding)
            scored.append(
                SearchMatch(
                    entity_type="document_chunk",
                    entity_id=rec.entity_id,
                    parent_id=rec.parent_id,
                    text=rec.text,
                    similarity=sim,
                    page_number=rec.page_number,
                    language=rec.language,
                    metadata=dict(rec.metadata),
                )
            )
        scored.sort(key=lambda m: m.similarity, reverse=True)
        return scored[:top_k]

    def search_schemes(
        self,
        query_embedding: list[float],
        top_k: int = 10,
    ) -> list[SearchMatch]:
        if len(query_embedding) != self.expected_dim:
            raise ValueError(
                f"Query embedding dimension must be {self.expected_dim}, got {len(query_embedding)}."
            )
        scored: list[SearchMatch] = []
        for (entity_type, _), rec in self._records.items():
            if entity_type != "scheme":
                continue
            sim = cosine_similarity(query_embedding, rec.embedding)
            scored.append(
                SearchMatch(
                    entity_type="scheme",
                    entity_id=rec.entity_id,
                    parent_id=rec.parent_id,
                    text=rec.text,
                    similarity=sim,
                    page_number=None,
                    language=rec.language,
                    metadata=dict(rec.metadata),
                )
            )
        scored.sort(key=lambda m: m.similarity, reverse=True)
        return scored[:top_k]

    def count(self) -> int:
        return len(self._records)


class SupabasePgVectorStore:
    """Supabase PostgREST + pgvector (`halfvec(1024)`) adapter aligned with Laptop 1's schema."""

    def __init__(
        self,
        config: AIConfig | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.config = config or get_ai_config()
        if not self.config.has_supabase:
            raise RuntimeError(
                "SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY (or SUPABASE_ANON_KEY) must be configured."
            )
        self._base_url = self.config.supabase_url.rstrip("/")
        self._headers = {
            "apikey": self.config.supabase_key,
            "Authorization": f"Bearer {self.config.supabase_key}",
            "Content-Type": "application/json",
            "Prefer": "resolution=merge-duplicates,return=minimal",
        }
        self._client = http_client or httpx.Client(timeout=self.config.request_timeout_seconds)

    def _table_for(self, entity_type: str) -> str:
        return (
            self.config.supabase_scheme_embeddings_table
            if entity_type == "scheme"
            else self.config.supabase_doc_chunks_table
        )

    def has_embedding(
        self,
        entity_type: str,
        entity_id: str,
        content_hash: str,
        embedding_model: str,
        embedding_dim: int = 1024,
    ) -> bool:
        table = self._table_for(entity_type)
        resp = self._client.get(
            f"{self._base_url}/rest/v1/{table}",
            headers=self._headers,
            params={
                "select": "entity_id",
                "entity_id": f"eq.{entity_id}",
                "content_hash": f"eq.{content_hash}",
                "embedding_model": f"eq.{embedding_model}",
                "embedding_dim": f"eq.{embedding_dim}",
                "limit": "1",
            },
        )
        resp.raise_for_status()
        rows = resp.json()
        return bool(rows)

    def upsert_embeddings(self, records: list[EmbeddingRecord]) -> int:
        grouped: dict[str, list[dict[str, Any]]] = {}
        inserted = 0

        for rec in records:
            if len(rec.embedding) != self.config.embedding_dim:
                raise ValueError(
                    f"Supabase halfvec(1024) requires {self.config.embedding_dim} dims, got {len(rec.embedding)}."
                )
            if self.has_embedding(
                entity_type=rec.entity_type,
                entity_id=rec.entity_id,
                content_hash=rec.content_hash,
                embedding_model=rec.embedding_model,
                embedding_dim=rec.embedding_dim,
            ):
                continue

            table = self._table_for(rec.entity_type)
            row = {
                "entity_id": rec.entity_id,
                "parent_id": rec.parent_id,
                "content_hash": rec.content_hash,
                "content": rec.text,
                "embedding": format_halfvec_literal(rec.embedding),
                "embedding_model": rec.embedding_model,
                "embedding_dim": rec.embedding_dim,
                "task_type": rec.task_type.value,
                "page_number": rec.page_number,
                "language": rec.language.value,
                "metadata": rec.metadata,
            }
            grouped.setdefault(table, []).append(row)
            inserted += 1

        for table, rows in grouped.items():
            resp = self._client.post(
                f"{self._base_url}/rest/v1/{table}",
                headers=self._headers,
                json=rows,
            )
            resp.raise_for_status()
        return inserted

    def search_document_chunks(
        self,
        query_embedding: list[float],
        top_k: int = 12,
        document_id: str | None = None,
        scheme_id: str | None = None,
    ) -> list[SearchMatch]:
        payload: dict[str, Any] = {
            "query_embedding": format_halfvec_literal(query_embedding),
            "match_count": top_k,
            "filter_document_id": document_id,
            "filter_scheme_id": scheme_id,
        }
        resp = self._client.post(
            f"{self._base_url}/rest/v1/rpc/{self.config.supabase_match_documents_rpc}",
            headers=self._headers,
            json=payload,
        )
        if resp.status_code == 404:
            return []
        resp.raise_for_status()
        return [
            SearchMatch(
                entity_type="document_chunk",
                entity_id=str(row.get("entity_id") or row.get("chunk_id") or row.get("id")),
                parent_id=str(row.get("parent_id") or row.get("document_id", "")),
                text=str(row.get("chunk_text") or row.get("content") or row.get("text", "")),
                similarity=float(row.get("similarity", 0.0)),
                page_number=row.get("page_number"),
                language=LanguageCode(row.get("language", "en")),
                metadata=row.get("metadata") or {},
            )
            for row in resp.json()
        ]

    def search_schemes(
        self,
        query_embedding: list[float],
        top_k: int = 10,
    ) -> list[SearchMatch]:
        payload = {
            "query_embedding": format_halfvec_literal(query_embedding),
            "match_count": top_k,
        }
        resp = self._client.post(
            f"{self._base_url}/rest/v1/rpc/{self.config.supabase_match_schemes_rpc}",
            headers=self._headers,
            json=payload,
        )
        resp.raise_for_status()
        results: list[SearchMatch] = []
        for idx, row in enumerate(resp.json()):
            sid = str(row.get("scheme_id") or row.get("parent_id") or row.get("id") or idx)
            meta = dict(row.get("metadata") or {})
            if row.get("name") and "title" not in meta:
                meta["title"] = row["name"]
            if row.get("official_url") and "source_url" not in meta:
                meta["source_url"] = row["official_url"]
            for k in ("level", "state", "category", "ministry", "slug"):
                if row.get(k) and k not in meta:
                    meta[k] = row[k]
            results.append(
                SearchMatch(
                    entity_type="scheme",
                    entity_id=str(row.get("entity_id") or row.get("id") or f"scheme-{sid}-{idx}"),
                    parent_id=sid,
                    text=str(row.get("chunk_text") or row.get("content") or row.get("text", "")),
                    similarity=float(row.get("similarity", 0.0)),
                    page_number=None,
                    language=LanguageCode(row.get("language", "en")),
                    metadata=meta,
                )
            )
        return results

    def search_schemes_lexical(
        self,
        keywords: list[str],
        state: str | None = None,
        top_k: int = 15,
    ) -> list[SearchMatch]:
        """Metadata- and keyword-filtered PostgREST search over public.schemes."""
        params: dict[str, str] = {
            "select": "id,slug,name,description,benefit_summary,eligibility_rules,required_documents,missing_fields,category,ministry,level,state,official_url,source_name,source_url",
            "limit": str(top_k),
        }
        or_parts: list[str] = []
        for kw in [k.strip() for k in keywords if k and len(k.strip()) >= 3][:4]:
            safe = kw.replace(",", " ").replace("(", "").replace(")", "")
            or_parts.append(f"name.ilike.*{safe}*")
            or_parts.append(f"description.ilike.*{safe}*")
            or_parts.append(f"benefit_summary.ilike.*{safe}*")
            or_parts.append(f"category.ilike.*{safe}*")
        if or_parts:
            params["or"] = f"({','.join(or_parts)})"
        if state:
            clean_state = state.strip().replace(",", "")
            params["state"] = f"in.({clean_state},central,Central,all)"

        try:
            resp = self._client.get(
                f"{self._base_url}/rest/v1/{self.config.supabase_schemes_table}",
                headers=self._headers,
                params=params,
            )
            resp.raise_for_status()
            rows = resp.json()
        except httpx.HTTPError:
            return []

        matches: list[SearchMatch] = []
        for idx, row in enumerate(rows):
            sid = str(row.get("id") or idx)
            text = " ".join(
                str(row.get(k) or "")
                for k in (
                    "name", "category", "state", "ministry", "benefit_summary",
                    "eligibility_rules", "required_documents", "missing_fields", "description",
                )
            ).strip()
            meta = {
                "scheme_id": sid,
                "title": row.get("name") or "",
                "source_url": row.get("source_url") or row.get("official_url") or "",
                "level": row.get("level") or "",
                "state": row.get("state") or "central",
                "category": row.get("category") or "",
                "ministry": row.get("ministry") or "",
                "slug": row.get("slug") or "",
                "source_name": row.get("source_name") or "",
            }
            matches.append(
                SearchMatch(
                    entity_type="scheme",
                    entity_id=f"scheme-{sid}",
                    parent_id=sid,
                    text=text[:1500],
                    similarity=0.62,
                    page_number=None,
                    language=LanguageCode.EN,
                    metadata=meta,
                )
            )
        return matches

    def fetch_schemes(self) -> list[dict[str, Any]]:
        resp = self._client.get(
            f"{self._base_url}/rest/v1/{self.config.supabase_schemes_table}",
            headers=self._headers,
            params={"select": "*"},
        )
        resp.raise_for_status()
        return list(resp.json())

    def count(self) -> int:
        resp = self._client.get(
            f"{self._base_url}/rest/v1/{self.config.supabase_doc_chunks_table}",
            headers={**self._headers, "Prefer": "count=exact"},
            params={"select": "entity_id", "limit": "1"},
        )
        resp.raise_for_status()
        content_range = resp.headers.get("content-range", "*/0")
        total = content_range.split("/")[-1]
        return int(total) if total.isdigit() else 0


def build_vector_store(config: AIConfig | None = None) -> VectorStoreProtocol:
    """Return SupabasePgVectorStore when configured, else InMemoryPgVectorMirror."""
    cfg = config or get_ai_config()
    if cfg.has_supabase:
        return SupabasePgVectorStore(config=cfg)
    if cfg.allow_offline_fallback:
        return InMemoryPgVectorMirror(expected_dim=cfg.embedding_dim)
    raise RuntimeError("Supabase pgvector is not configured and offline fallback is disabled.")
