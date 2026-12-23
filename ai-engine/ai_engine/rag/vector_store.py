"""Replaceable VectorStore abstraction with MongoDB Atlas and Local adapters."""

from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from ai_engine.config import AIEngineConfig, get_config
from ai_engine.models.schemas import DocumentChunk

logger = logging.getLogger(__name__)


@dataclass
class ScoredChunk:
    chunk: DocumentChunk
    score: float


class VectorStore(ABC):
    """Abstract vector-store interface for RAG retrieval."""

    @abstractmethod
    def upsert_chunks(self, chunks: List[DocumentChunk], embeddings: np.ndarray) -> int:
        """Store or update document chunks and their vector embeddings."""

    @abstractmethod
    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 10,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[ScoredChunk]:
        """Return top_k most similar chunks matching optional metadata filters."""

    @abstractmethod
    def delete_document(self, document_id: str) -> int:
        """Delete all chunks belonging to document_id."""

    @abstractmethod
    def count(self) -> int:
        """Return total stored chunks."""


class LocalVectorStore(VectorStore):
    """Lightweight local development vector store using NumPy cosine similarity."""

    def __init__(self, persist_path: Optional[str] = None) -> None:
        self._chunks: Dict[str, DocumentChunk] = {}
        self._embeddings: Dict[str, np.ndarray] = {}
        self._persist_path = Path(persist_path) if persist_path else None
        if self._persist_path and self._persist_path.exists():
            self._load()

    def upsert_chunks(self, chunks: List[DocumentChunk], embeddings: np.ndarray) -> int:
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings must have identical length")
        for chunk, emb in zip(chunks, embeddings):
            self._chunks[chunk.chunk_id] = chunk
            vec = np.asarray(emb, dtype=np.float32)
            norm = float(np.linalg.norm(vec))
            self._embeddings[chunk.chunk_id] = vec / norm if norm > 0 else vec
        if self._persist_path:
            self._save()
        return len(chunks)

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 10,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[ScoredChunk]:
        if not self._chunks:
            return []

        q = np.asarray(query_embedding, dtype=np.float32)
        q_norm = float(np.linalg.norm(q))
        if q_norm > 0:
            q = q / q_norm

        results: List[ScoredChunk] = []
        for cid, chunk in self._chunks.items():
            if not self._matches_filters(chunk, filters):
                continue
            emb = self._embeddings[cid]
            score = float(np.dot(q, emb)) if emb.shape == q.shape else 0.0
            results.append(ScoredChunk(chunk=chunk, score=score))

        results.sort(key=lambda item: item.score, reverse=True)
        return results[:top_k]

    def delete_document(self, document_id: str) -> int:
        to_remove = [
            cid for cid, c in self._chunks.items() if c.document_id == document_id
        ]
        for cid in to_remove:
            self._chunks.pop(cid, None)
            self._embeddings.pop(cid, None)
        if self._persist_path and to_remove:
            self._save()
        return len(to_remove)

    def count(self) -> int:
        return len(self._chunks)

    @staticmethod
    def _matches_filters(
        chunk: DocumentChunk, filters: Optional[Dict[str, Any]]
    ) -> bool:
        if not filters:
            return True
        for key, val in filters.items():
            if val is None:
                continue
            if key == "document_id" and chunk.document_id != val:
                return False
            elif key == "scheme_id" and chunk.metadata.get("scheme_id") != val:
                return False
            elif key == "document_type" and chunk.document_type.value != val:
                return False
        return True

    def _save(self) -> None:
        assert self._persist_path is not None
        self._persist_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            cid: {
                "chunk": chunk.model_dump(mode="json"),
                "embedding": self._embeddings[cid].tolist(),
            }
            for cid, chunk in self._chunks.items()
        }
        self._persist_path.write_text(json.dumps(payload), encoding="utf-8")

    def _load(self) -> None:
        assert self._persist_path is not None
        try:
            data = json.loads(self._persist_path.read_text(encoding="utf-8"))
            for cid, entry in data.items():
                self._chunks[cid] = DocumentChunk(**entry["chunk"])
                self._embeddings[cid] = np.asarray(entry["embedding"], dtype=np.float32)
        except Exception as exc:
            logger.warning("Failed to load local vector store cache: %s", exc)


class MongoAtlasVectorStore(VectorStore):
    """MongoDB Atlas Vector Search adapter (intended production backend)."""

    def __init__(
        self,
        mongodb_uri: str,
        db_name: str = "jansaarthi_ai",
        collection_name: str = "document_chunks",
        vector_index: str = "vector_index",
    ) -> None:
        try:
            from pymongo import MongoClient, UpdateOne
        except ImportError as exc:
            raise RuntimeError(
                "pymongo is required for MongoAtlasVectorStore. Install pymongo or use LocalVectorStore."
            ) from exc

        self._client = MongoClient(mongodb_uri)
        self._collection = self._client[db_name][collection_name]
        self._vector_index = vector_index
        self._UpdateOne = UpdateOne

    def upsert_chunks(self, chunks: List[DocumentChunk], embeddings: np.ndarray) -> int:
        ops = []
        for chunk, emb in zip(chunks, embeddings):
            doc = chunk.model_dump(mode="json")
            doc["_id"] = chunk.chunk_id
            doc["embedding"] = np.asarray(emb, dtype=float).tolist()
            ops.append(self._UpdateOne({"_id": chunk.chunk_id}, {"$set": doc}, upsert=True))
        if ops:
            self._collection.bulk_write(ops)
        return len(ops)

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 10,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[ScoredChunk]:
        stage: Dict[str, Any] = {
            "index": self._vector_index,
            "path": "embedding",
            "queryVector": np.asarray(query_embedding, dtype=float).tolist(),
            "numCandidates": max(top_k * 5, 50),
            "limit": top_k,
        }
        if filters:
            clean_filters = {k: v for k, v in filters.items() if v is not None}
            if clean_filters:
                stage["filter"] = clean_filters

        pipeline = [
            {"$vectorSearch": stage},
            {"$addFields": {"score": {"$meta": "vectorSearchScore"}}},
        ]
        results: List[ScoredChunk] = []
        for doc in self._collection.aggregate(pipeline):
            score = float(doc.pop("score", 0.0))
            doc.pop("_id", None)
            doc.pop("embedding", None)
            results.append(ScoredChunk(chunk=DocumentChunk(**doc), score=score))
        return results

    def delete_document(self, document_id: str) -> int:
        res = self._collection.delete_many({"document_id": document_id})
        return int(res.deleted_count)

    def count(self) -> int:
        return int(self._collection.count_documents({}))


def create_vector_store(config: Optional[AIEngineConfig] = None) -> VectorStore:
    """Instantiate MongoAtlasVectorStore when configured, else LocalVectorStore."""
    cfg = config or get_config()
    if cfg.vector_store_backend == "mongodb" or (
        cfg.vector_store_backend == "auto" and cfg.has_mongodb_credentials
    ):
        return MongoAtlasVectorStore(
            mongodb_uri=cfg.mongodb_uri,
            db_name=cfg.mongodb_db,
            collection_name=cfg.mongodb_collection,
            vector_index=cfg.mongodb_vector_index,
        )
    return LocalVectorStore(persist_path=cfg.local_vector_store_path or None)
