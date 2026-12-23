"""Complete RAG Pipeline: Ingestion, Retrieval, Reranking, Contradiction Check, Grounded QA."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional

from ai_engine.config import AIEngineConfig, get_config
from ai_engine.models.schemas import (
    ChatRequest,
    ChatResponse,
    Citation,
    ConversationMessage,
    ConversationRecord,
    LanguageCode,
    ProcessedDocument,
)
from ai_engine.multilingual.translator import (
    expand_query_multilingual,
    get_localized_message,
)
from ai_engine.processing.language import detect_language
from ai_engine.rag.chunker import SemanticChunker
from ai_engine.rag.embeddings import EmbeddingProvider, create_embedding_provider
from ai_engine.rag.llm import LLMBackend, create_llm_backend
from ai_engine.rag.reranker import HybridReranker
from ai_engine.rag.vector_store import ScoredChunk, VectorStore, create_vector_store
from ai_engine.security.pii import sanitize_untrusted_text

_AMOUNT_RE = re.compile(r"(?:rs\.?|inr|₹)\s*[\d,]+(?:\.\d+)?(?:\s*(?:lakh|crore))?", re.IGNORECASE)
_DATE_RE = re.compile(
    r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b|\b\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}\b",
    re.IGNORECASE,
)


class RAGPipeline:
    """End-to-end RAG orchestrator for Indian government documents."""

    def __init__(
        self,
        config: Optional[AIEngineConfig] = None,
        vector_store: Optional[VectorStore] = None,
        embedding_provider: Optional[EmbeddingProvider] = None,
        llm_backend: Optional[LLMBackend] = None,
    ) -> None:
        self.config = config or get_config()
        self.chunker = SemanticChunker(
            chunk_size=self.config.chunk_size,
            chunk_overlap=self.config.chunk_overlap,
        )
        self.embeddings = embedding_provider or create_embedding_provider(self.config)
        self.vector_store = vector_store or create_vector_store(self.config)
        self.reranker = HybridReranker()
        self.llm = llm_backend or create_llm_backend(self.config)
        self._conversations: Dict[str, ConversationRecord] = {}

    def ingest_document(
        self,
        processed_doc: ProcessedDocument,
        scheme_id: Optional[str] = None,
    ) -> int:
        """Chunk, embed, and index a ProcessedDocument into the vector store."""
        chunks = self.chunker.chunk_document(processed_doc, scheme_id=scheme_id)
        if not chunks:
            return 0
        texts = [sanitize_untrusted_text(c.text) for c in chunks]
        vectors = self.embeddings.embed_texts(texts)
        return self.vector_store.upsert_chunks(chunks, vectors)

    def answer_question(self, request: ChatRequest) -> ChatResponse:
        """Answer a citizen question with grounded citations and safety checks."""
        conv_id = request.conversationId or str(uuid.uuid4())
        target_lang = request.language or detect_language(request.message)

        expanded_terms = expand_query_multilingual(request.message)
        augmented_query = (
            f"{request.message} {' '.join(expanded_terms)}".strip()
            if expanded_terms
            else request.message
        )
        query_vec = self.embeddings.embed_query(augmented_query)

        filters: Dict[str, Optional[str]] = {}
        if request.documentId:
            filters["document_id"] = request.documentId
        if request.schemeId:
            filters["scheme_id"] = request.schemeId

        raw_hits = self.vector_store.search(
            query_embedding=query_vec,
            top_k=self.config.top_k_retrieve,
            filters=filters or None,
        )
        reranked = self.reranker.rerank(
            query=request.message,
            candidates=raw_hits,
            top_k=self.config.top_k_rerank,
        )

        # Filter by minimum relevance score to prevent hallucinated/unsupported answers
        relevant = [
            item for item in reranked if item.score >= self.config.min_relevance_score
        ]

        if not relevant:
            insufficient_msg = get_localized_message("insufficient_evidence", target_lang)
            response = ChatResponse(
                reply=insufficient_msg,
                official_statements=[],
                ai_explanation=insufficient_msg,
                citations=[],
                conversationId=conv_id,
                language=target_lang,
                has_sufficient_evidence=False,
                has_contradictions=False,
                warnings=["No sufficiently relevant document evidence found."],
            )
            self._record_turn(conv_id, request, response)
            return response

        has_contradictions = self._detect_chunk_contradictions(relevant)
        official_stmts, ai_expl, reply = self.llm.generate_grounded_answer(
            query=request.message,
            chunks=relevant,
            target_lang=target_lang,
            explain_like_citizen=request.explain_like_citizen,
            has_contradictions=has_contradictions,
        )

        citations = [
            Citation(
                title=item.chunk.metadata.get("title") or item.chunk.source_name,
                source=f"{item.chunk.source_name} (Page {item.chunk.page_number})",
                url=None,
                snippet=item.chunk.text[:240].replace("\n", " ").strip(),
                page_number=item.chunk.page_number,
                document_id=item.chunk.document_id,
                score=item.score,
            )
            for item in relevant[:3]
        ]

        warnings: List[str] = []
        if has_contradictions:
            warnings.append(
                "Retrieved documents contain potentially conflicting dates or monetary limits."
            )

        response = ChatResponse(
            reply=reply,
            official_statements=official_stmts,
            ai_explanation=ai_expl,
            citations=citations,
            conversationId=conv_id,
            language=target_lang,
            has_sufficient_evidence=True,
            has_contradictions=has_contradictions,
            warnings=warnings,
        )
        self._record_turn(conv_id, request, response)
        return response

    def get_history(self) -> List[ConversationRecord]:
        """Return recorded conversation histories."""
        return list(self._conversations.values())

    def _record_turn(
        self, conv_id: str, req: ChatRequest, resp: ChatResponse
    ) -> None:
        record = self._conversations.get(conv_id)
        if record is None:
            record = ConversationRecord(
                conversationId=conv_id,
                documentId=req.documentId,
                schemeId=req.schemeId,
            )
            self._conversations[conv_id] = record

        record.messages.append(
            ConversationMessage(
                role="user",
                content=req.message,
                language=req.language,
            )
        )
        record.messages.append(
            ConversationMessage(
                role="assistant",
                content=resp.reply,
                language=resp.language,
                citations=resp.citations,
            )
        )
        record.updatedAt = datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _detect_chunk_contradictions(chunks: List[ScoredChunk]) -> bool:
        """Flag when multiple distinct documents report conflicting amounts or dates."""
        doc_ids = {c.chunk.document_id for c in chunks}
        if len(doc_ids) < 2:
            return False

        amounts_by_doc: Dict[str, set] = {}
        dates_by_doc: Dict[str, set] = {}
        for c in chunks:
            did = c.chunk.document_id
            amts = {a.lower().strip() for a in _AMOUNT_RE.findall(c.chunk.text)}
            dts = {d.lower().strip() for d in _DATE_RE.findall(c.chunk.text)}
            if amts:
                amounts_by_doc.setdefault(did, set()).update(amts)
            if dts:
                dates_by_doc.setdefault(did, set()).update(dts)

        if len(amounts_by_doc) >= 2:
            sets = list(amounts_by_doc.values())
            if len(set().union(*sets)) > len(sets[0]):
                return True
        if len(dates_by_doc) >= 2:
            sets = list(dates_by_doc.values())
            if len(set().union(*sets)) > len(sets[0]):
                return True
        return False
