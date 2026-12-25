"""Hybrid reranker combining dense vector score, lexical overlap, and keyphrase boosts."""

from __future__ import annotations

import re

from ai_engine.multilingual.translator import expand_query_multilingual
from ai_engine.rag.vector_store import ScoredChunk

_TOKEN_RE = re.compile(r"[\w\u0900-\u097F\u0C00-\u0C7F]+", re.UNICODE)
_STOPWORDS = frozenset(
    {"the", "is", "are", "was", "were", "in", "on", "of", "for", "to", "a", "an", "and", "or", "what", "who", "how"}
)


class HybridReranker:
    """Reranks retrieved chunks using dense similarity + multilingual lexical overlap."""

    def rerank(
        self,
        query: str,
        candidates: list[ScoredChunk],
        top_k: int = 5,
    ) -> list[ScoredChunk]:
        if not candidates:
            return []

        q_tokens = [
            t.lower()
            for t in _TOKEN_RE.findall(query)
            if t.lower() not in _STOPWORDS and len(t) > 1
        ]
        expanded = [t.lower() for t in expand_query_multilingual(query)]
        all_terms = set(q_tokens + expanded)

        reranked: list[ScoredChunk] = []
        for item in candidates:
            chunk_low = item.chunk.text.lower()
            chunk_tokens = set(_TOKEN_RE.findall(chunk_low))

            if all_terms:
                overlap_hits = sum(
                    1 for term in all_terms if (term in chunk_tokens or term in chunk_low)
                )
                lexical_score = min(1.0, overlap_hits / max(1, len(q_tokens) + 1))
            else:
                overlap_hits = 0
                lexical_score = 0.0

            # Boost chunks that contain specific numbers/dates/monetary amounts if query asks about them
            numeric_boost = 0.0
            if (
                any(k in query.lower() for k in ("how much", "amount", "income", "date", "deadline", "age", "कितना", "ఎంత"))
                and re.search(r"\b\d+(?:,\d+)*(?:\.\d+)?\b", chunk_low)
            ):
                numeric_boost = 0.12

            combined = (0.55 * max(0.0, item.score)) + (0.35 * lexical_score) + numeric_boost
            if all_terms and overlap_hits == 0:
                combined *= 0.25
            reranked.append(ScoredChunk(chunk=item.chunk, score=round(combined, 4)))

        reranked.sort(key=lambda item: item.score, reverse=True)
        return reranked[:top_k]
