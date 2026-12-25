"""Embedding generation with SentenceTransformer support and offline multilingual fallback."""

from __future__ import annotations

import hashlib
import logging
import re
from abc import ABC, abstractmethod

import numpy as np

from ai_engine.config import AIEngineConfig, get_config
from ai_engine.multilingual.translator import CONCEPT_GLOSSARY

logger = logging.getLogger(__name__)
_WORD_RE = re.compile(r"[\w\u0900-\u097F\u0C00-\u0C7F]+", re.UNICODE)


class EmbeddingProvider(ABC):
    """Abstract interface for text embeddings."""

    dimension: int

    @abstractmethod
    def embed_texts(self, texts: list[str]) -> np.ndarray:
        """Return an (N, D) float32 L2-normalized embedding matrix."""

    def embed_query(self, text: str) -> np.ndarray:
        """Return a (D,) float32 L2-normalized embedding vector."""
        return self.embed_texts([text])[0]


class HashingMultilingualEmbeddingProvider(EmbeddingProvider):
    """Deterministic, zero-credential multilingual embedding provider.

    Combines word n-grams, character trigrams (for EN/HI/TE morphology), and
    shared cross-lingual concept buckets so queries in Hindi or Telugu align
    with English government notifications even offline.
    """

    def __init__(self, dimension: int = 384) -> None:
        self.dimension = dimension

    def embed_texts(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dimension), dtype=np.float32)

        matrix = np.zeros((len(texts), self.dimension), dtype=np.float32)
        for row_idx, text in enumerate(texts):
            vec = matrix[row_idx]
            low = (text or "").lower()
            tokens = _WORD_RE.findall(low)

            for tok in tokens:
                self._add_feature(vec, f"w:{tok}", 1.5)
                if len(tok) >= 3:
                    for i in range(len(tok) - 2):
                        self._add_feature(vec, f"c3:{tok[i:i+3]}", 0.5)

            # Cross-lingual concept projection
            for concept, (en_t, hi_t, te_t) in CONCEPT_GLOSSARY.items():
                if any(term in low for term in en_t + hi_t + te_t):
                    self._add_feature(vec, f"concept:{concept}", 3.0)

            norm = float(np.linalg.norm(vec))
            if norm > 0.0:
                vec /= norm

        return matrix

    def _add_feature(self, vec: np.ndarray, feature: str, weight: float) -> None:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        h = int.from_bytes(digest, "little")
        idx = h % self.dimension
        sign = 1.0 if ((h >> 1) & 1) else -1.0
        vec[idx] += sign * weight


class SentenceTransformerEmbeddingProvider(EmbeddingProvider):
    """Hugging Face / SentenceTransformers embedding provider."""

    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model_name)
        self.dimension = int(self._model.get_sentence_embedding_dimension())

    def embed_texts(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dimension), dtype=np.float32)
        embs = self._model.encode(texts, normalize_embeddings=True)
        return np.asarray(embs, dtype=np.float32)


def create_embedding_provider(config: AIEngineConfig | None = None) -> EmbeddingProvider:
    """Create the configured embedding provider with safe offline fallback."""
    cfg = config or get_config()
    if cfg.embedding_backend in ("sentence_transformers", "huggingface"):
        return SentenceTransformerEmbeddingProvider(cfg.embedding_model_name)
    if cfg.embedding_backend == "auto":
        try:
            import sentence_transformers  # noqa: F401
            # Only load if explicitly cached/available; otherwise fallback cleanly
            return SentenceTransformerEmbeddingProvider(cfg.embedding_model_name)
        except (ImportError, OSError, RuntimeError):
            logger.info(
                "Using HashingMultilingualEmbeddingProvider (offline/local fallback)."
            )
    return HashingMultilingualEmbeddingProvider(dimension=cfg.embedding_dim)
