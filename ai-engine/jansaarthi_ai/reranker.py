"""Hybrid Reciprocal Rank Fusion (RRF) and Cross-Encoder Reranker."""

from __future__ import annotations

import logging
import math
import re
from dataclasses import dataclass

from jansaarthi_ai.schemas import SearchMatch

logger = logging.getLogger(__name__)

_TOKEN_RE = re.compile(r"[\w\u0900-\u097F\u0C00-\u0C7F]+", re.UNICODE)
_NUMBER_RE = re.compile(r"\b\d+(?:[.,]\d+)?\b")


def reciprocal_rank_fusion(
    dense_list: list[SearchMatch],
    lexical_list: list[SearchMatch],
    *,
    k: int = 60,
) -> dict[str, float]:
    """Compute Reciprocal Rank Fusion scores across dense and lexical rankings."""
    scores: dict[str, float] = {}
    for rank, item in enumerate(dense_list, start=1):
        scores[item.entity_id] = scores.get(item.entity_id, 0.0) + (1.0 / (k + rank))
    for rank, item in enumerate(lexical_list, start=1):
        scores[item.entity_id] = scores.get(item.entity_id, 0.0) + (1.0 / (k + rank))
    return scores


@dataclass(frozen=True)
class RerankResult:
    score: float
    model: str


class CrossEncoderReranker:
    """Query-document pair cross-encoder reranker (BGE-reranker when available, deterministic pair-interaction fallback)."""

    def __init__(self, model_name: str = "BAAI/bge-reranker-base", *, enable_transformer: bool = False) -> None:
        self.model_name = model_name
        self._cross_encoder = None
        if enable_transformer:
            try:
                from sentence_transformers import CrossEncoder  # type: ignore[import-not-found]

                self._cross_encoder = CrossEncoder(model_name)
            except Exception as exc:  # noqa: BLE001
                logger.info("CrossEncoder '%s' unavailable (%s); using pair-interaction scorer", model_name, type(exc).__name__)

    @staticmethod
    def _pair_interaction_score(query: str, document: str) -> float:
        """Compute joint query-document relevance score via token coverage, bigram proximity, and entity match."""
        q_tokens = [t.lower() for t in _TOKEN_RE.findall(query) if len(t) >= 2]
        d_tokens = [t.lower() for t in _TOKEN_RE.findall(document) if len(t) >= 2]
        if not q_tokens or not d_tokens:
            return 0.0

        d_set = set(d_tokens)
        q_set = set(q_tokens)
        coverage = len(q_set & d_set) / len(q_set)

        # Bigram phrase interaction
        q_bigrams = {(q_tokens[i], q_tokens[i + 1]) for i in range(len(q_tokens) - 1)}
        d_bigrams = {(d_tokens[i], d_tokens[i + 1]) for i in range(len(d_tokens) - 1)}
        bigram_overlap = (len(q_bigrams & d_bigrams) / len(q_bigrams)) if q_bigrams else coverage

        # Exact numeric / threshold alignment
        q_nums = set(_NUMBER_RE.findall(query))
        d_nums = set(_NUMBER_RE.findall(document))
        num_bonus = (0.15 * (len(q_nums & d_nums) / len(q_nums))) if q_nums else 0.0

        raw = (0.60 * coverage) + (0.25 * bigram_overlap) + num_bonus
        # Sigmoid calibration into (0, 1)
        return round(1.0 / (1.0 + math.exp(-4.0 * (raw - 0.35))), 4)

    def score_pairs(self, query: str, documents: list[str]) -> list[RerankResult]:
        if not documents:
            return []
        if self._cross_encoder is not None:
            pairs = [(query, doc) for doc in documents]
            raw_scores = self._cross_encoder.predict(pairs)
            return [
                RerankResult(
                    score=round(1.0 / (1.0 + math.exp(-float(s))), 4),
                    model=self.model_name,
                )
                for s in raw_scores
            ]
        return [
            RerankResult(
                score=self._pair_interaction_score(query, doc),
                model="pair-interaction-cross-scorer-v1",
            )
            for doc in documents
        ]
