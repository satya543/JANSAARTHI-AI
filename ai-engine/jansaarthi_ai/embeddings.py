"""Jina Embeddings v3 service (`jina-embeddings-v3`, 1024 dimensions).

Features:
- Explicitly requests `dimensions=1024` and `normalized=True` to match Supabase `halfvec(1024)`.
- Maps `RETRIEVAL_DOCUMENT` -> `retrieval.passage` and `RETRIEVAL_QUERY` -> `retrieval.query`.
- Batch embedding with configurable batch size.
- Exponential backoff retry handling.
- Thread-safe token/interval rate limiting.
- Content-hash in-memory + optional JSON disk cache.
- Model version tracking on every embedding result.
- Deterministic 1024-dim offline fallback ONLY when `allow_offline_fallback=True`
  and no `JINA_API_KEY` is configured.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from jansaarthi_ai.config import AIConfig, get_ai_config
from jansaarthi_ai.schemas import EmbeddingTaskType

# Simple multilingual token normalization fallback for offline deterministic embeddings.
_WORD_RE = re.compile(r"[\w\u0900-\u097F\u0C00-\u0C7F]+", re.UNICODE)

# Minimal cross-lingual concept aliases used ONLY by offline fallback tests/dev.
_OFFLINE_CONCEPT_ALIASES: dict[str, str] = {
    # Hindi
    "आय": "income",
    "वार्षिक": "annual",
    "परिवार": "family",
    "किसान": "farmer",
    "छात्रवृत्ति": "scholarship",
    "शिक्षा": "education",
    "आयु": "age",
    "उम्र": "age",
    "दस्तावेज": "document",
    "दस्तावेज़": "document",
    "योजना": "scheme",
    "पात्रता": "eligibility",
    "अंतिम": "deadline",
    "तिथि": "date",
    "लाभ": "benefit",
    "पेंशन": "pension",
    "भूमि": "land",
    "आंध्र": "andhra",
    # Telugu
    "ఆదాయం": "income",
    "వార్షిక": "annual",
    "కుటుంబం": "family",
    "రైతు": "farmer",
    "రైతులు": "farmer",
    "ఉపకారవేతనం": "scholarship",
    "స్కాలర్‌షిప్": "scholarship",
    "విద్య": "education",
    "వయస్సు": "age",
    "పత్రాలు": "document",
    "పథకం": "scheme",
    "అర్హత": "eligibility",
    "చివరి": "deadline",
    "తేదీ": "date",
    "ప్రయోజనం": "benefit",
    "పెన్షన్": "pension",
    "భూమి": "land",
    "ఆంధ్ర": "andhra",
}


def compute_content_hash(text: str) -> str:
    """SHA-256 content hash used for caching and duplicate-embedding prevention."""
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()


def _normalize_vector(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vec))
    if norm == 0.0:
        return vec
    return [v / norm for v in vec]


def _offline_hash_embed(text: str, dim: int = 1024) -> list[float]:
    """Deterministic 1024-dim hashing embedding for offline dev/unit tests only."""
    vec = [0.0] * dim
    tokens = _WORD_RE.findall(text.lower())
    if not tokens:
        return vec

    expanded: list[str] = []
    for tok in tokens:
        expanded.append(tok)
        canonical = _OFFLINE_CONCEPT_ALIASES.get(tok)
        if canonical:
            expanded.append(canonical)
            expanded.append(canonical)  # Boost canonical cross-lingual bridge
        # Also include simple stem prefix for morphological match
        if len(tok) >= 5:
            expanded.append(tok[:5])

    for token in expanded:
        digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
        h = int.from_bytes(digest, "little")
        idx = h % dim
        sign = 1.0 if ((h >> 16) & 1) == 0 else -1.0
        vec[idx] += sign

    return _normalize_vector(vec)


@dataclass
class EmbeddingResult:
    vector: list[float]
    model: str
    dimensions: int
    task_type: EmbeddingTaskType
    content_hash: str
    cached: bool = False
    is_offline_fallback: bool = False


class _RateLimiter:
    """Minimal thread-safe interval rate limiter."""

    def __init__(self, requests_per_second: float) -> None:
        self._min_interval = (1.0 / requests_per_second) if requests_per_second > 0 else 0.0
        self._lock = threading.Lock()
        self._last_call = 0.0

    def wait(self) -> None:
        if self._min_interval <= 0:
            return
        with self._lock:
            now = time.monotonic()
            wait_for = self._min_interval - (now - self._last_call)
            if wait_for > 0:
                time.sleep(wait_for)
            self._last_call = time.monotonic()


_JINA_TASK_MAP: dict[EmbeddingTaskType, str] = {
    EmbeddingTaskType.RETRIEVAL_DOCUMENT: "retrieval.passage",
    EmbeddingTaskType.RETRIEVAL_QUERY: "retrieval.query",
}


class JinaEmbeddingService:
    """Jina AI `jina-embeddings-v3` service fixed to 1024 output dimensions."""

    def __init__(
        self,
        config: AIConfig | None = None,
        client_override: Any | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.config = config or get_ai_config()
        if self.config.embedding_dim != 1024:
            raise ValueError("Jina embedding dimension must be 1024.")
        self._client = client_override
        self._sleep_fn = sleep_fn
        self._rate_limiter = _RateLimiter(self.config.embedding_requests_per_second)
        self._cache: dict[str, list[float]] = {}
        self._cache_lock = threading.Lock()
        self._load_disk_cache()

    def _cache_key(self, text: str, task_type: EmbeddingTaskType) -> str:
        content_hash = compute_content_hash(text)
        return f"{self.config.embedding_model}:{self.config.embedding_dim}:{task_type.value}:{content_hash}"

    def _load_disk_cache(self) -> None:
        path_str = self.config.embedding_cache_path
        if not path_str:
            return
        path = Path(path_str)
        if not path.exists():
            return
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                self._cache.update(
                    {k: v for k, v in data.items() if isinstance(v, list) and len(v) == self.config.embedding_dim}
                )
        except (OSError, json.JSONDecodeError):
            pass

    def _persist_disk_cache(self) -> None:
        path_str = self.config.embedding_cache_path
        if not path_str:
            return
        path = Path(path_str)
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._cache_lock:
            path.write_text(json.dumps(self._cache), encoding="utf-8")

    def _get_http_client(self) -> Any:
        if self._client is not None:
            return self._client
        if not self.config.has_jina_embed:
            raise RuntimeError("JINA_API_KEY is not configured.")
        self._client = httpx.Client(timeout=self.config.request_timeout_seconds)
        return self._client

    def _call_remote_batch(
        self,
        texts: list[str],
        task_type: EmbeddingTaskType,
    ) -> list[list[float]]:
        client = self._get_http_client()
        last_exc: Exception | None = None
        jina_task = _JINA_TASK_MAP.get(task_type, "retrieval.passage")
        headers = {
            "Authorization": f"Bearer {self.config.jina_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.config.embedding_model,
            "task": jina_task,
            "dimensions": self.config.embedding_dim,
            "normalized": True,
            "input": texts,
        }

        for attempt in range(self.config.embedding_max_retries):
            self._rate_limiter.wait()
            try:
                response = client.post(
                    self.config.jina_api_url,
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                body = response.json()
                data = body.get("data", [])
                data_sorted = sorted(data, key=lambda item: item.get("index", 0))
                vectors: list[list[float]] = []
                for item in data_sorted:
                    values = [float(v) for v in item["embedding"]]
                    if len(values) != self.config.embedding_dim:
                        raise ValueError(
                            f"Expected {self.config.embedding_dim}-dim embedding from "
                            f"{self.config.embedding_model}, got {len(values)}."
                        )
                    vectors.append(values)
                if len(vectors) != len(texts):
                    raise ValueError(
                        f"Embedding count mismatch: requested {len(texts)}, got {len(vectors)}."
                    )
                return vectors
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                if attempt + 1 < self.config.embedding_max_retries:
                    self._sleep_fn(0.5 * (2**attempt))

        raise RuntimeError(f"Jina embedding request failed after retries: {last_exc}") from last_exc

    def embed_batch(
        self,
        texts: list[str],
        task_type: EmbeddingTaskType,
    ) -> list[EmbeddingResult]:
        """Embed a batch of texts using caching, rate limiting, and explicit 1024-dim config."""
        if not texts:
            return []

        results: list[EmbeddingResult | None] = [None] * len(texts)
        missing_indices: list[int] = []
        missing_texts: list[str] = []

        use_remote = (self._client is not None) or self.config.has_jina_embed
        if not use_remote and not self.config.allow_offline_fallback:
            raise RuntimeError(
                "JINA_API_KEY is missing and AI_ALLOW_OFFLINE_FALLBACK is disabled."
            )

        with self._cache_lock:
            for idx, text in enumerate(texts):
                key = self._cache_key(text, task_type)
                if key in self._cache:
                    results[idx] = EmbeddingResult(
                        vector=self._cache[key],
                        model=self.config.embedding_model if use_remote else "offline-hash-1024",
                        dimensions=self.config.embedding_dim,
                        task_type=task_type,
                        content_hash=compute_content_hash(text),
                        cached=True,
                        is_offline_fallback=not use_remote,
                    )
                else:
                    missing_indices.append(idx)
                    missing_texts.append(text)

        cache_updated = False
        batch_size = max(1, self.config.embedding_batch_size)
        for start in range(0, len(missing_texts), batch_size):
            sub_texts = missing_texts[start : start + batch_size]
            sub_indices = missing_indices[start : start + batch_size]

            if use_remote:
                vectors = self._call_remote_batch(sub_texts, task_type=task_type)
                model_label = self.config.embedding_model
                is_offline = False
            else:
                vectors = [
                    _offline_hash_embed(t, dim=self.config.embedding_dim) for t in sub_texts
                ]
                model_label = "offline-hash-1024"
                is_offline = True

            with self._cache_lock:
                for local_idx, orig_idx in enumerate(sub_indices):
                    text = texts[orig_idx]
                    vec = vectors[local_idx]
                    if len(vec) != self.config.embedding_dim:
                        raise ValueError(
                            f"Vector dimension mismatch: expected {self.config.embedding_dim}, got {len(vec)}."
                        )
                    key = self._cache_key(text, task_type)
                    self._cache[key] = vec
                    cache_updated = True
                    results[orig_idx] = EmbeddingResult(
                        vector=vec,
                        model=model_label,
                        dimensions=self.config.embedding_dim,
                        task_type=task_type,
                        content_hash=compute_content_hash(text),
                        cached=False,
                        is_offline_fallback=is_offline,
                    )

        if cache_updated:
            self._persist_disk_cache()

        return [r for r in results if r is not None]

    def embed_document(self, text: str) -> EmbeddingResult:
        return self.embed_batch([text], task_type=EmbeddingTaskType.RETRIEVAL_DOCUMENT)[0]

    def embed_documents(self, texts: list[str]) -> list[EmbeddingResult]:
        return self.embed_batch(texts, task_type=EmbeddingTaskType.RETRIEVAL_DOCUMENT)

    def embed_scheme(self, scheme_text: str) -> EmbeddingResult:
        return self.embed_batch([scheme_text], task_type=EmbeddingTaskType.RETRIEVAL_DOCUMENT)[0]

    def embed_query(self, query: str) -> EmbeddingResult:
        return self.embed_batch([query], task_type=EmbeddingTaskType.RETRIEVAL_QUERY)[0]
