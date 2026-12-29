"""Phase 2, 3, 5 & 8 tests: Chunking, Embeddings, Retrieval, Citations, QA, Multilingual, Missing Evidence."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from ai_engine.models.schemas import ChatRequest, LanguageCode
from ai_engine.processing import DocumentProcessor
from ai_engine.rag import (
    HashingMultilingualEmbeddingProvider,
    LocalVectorStore,
    RAGPipeline,
    SemanticChunker,
)


def test_rag_prompt_covers_scholarship_reimbursement_and_source_gaps():
    from jansaarthi_ai.rag import _INTENT_SYNONYMS, SYSTEM_PROMPT

    assert "fee reimbursement" in _INTENT_SYNONYMS["scholarship"]
    assert "tuition fee" in _INTENT_SYNONYMS["scholarship"]
    assert "required documents" in SYSTEM_PROMPT.lower()
    assert "state variants" in SYSTEM_PROMPT.lower()
    assert "never fill those gaps" in SYSTEM_PROMPT.lower()
    assert "cite the evidence for each scheme-specific claim" in SYSTEM_PROMPT.lower()
    assert "never silently map a near-match" in SYSTEM_PROMPT.lower()
    assert "never expose complete aadhaar or bank-account numbers" in SYSTEM_PROMPT.lower()


def test_chunking_preserves_page_numbers(sample_scheme_pdf: Path):
    doc = DocumentProcessor().process_file(str(sample_scheme_pdf), document_id="doc-chunk")
    chunks = SemanticChunker(chunk_size=300, chunk_overlap=50).chunk_document(doc)

    assert len(chunks) >= 2
    assert all(c.source_name == "pm_kisan_notification_2025.pdf" for c in chunks)
    page_numbers = {c.page_number for c in chunks}
    assert page_numbers == {1, 2}


def test_multilingual_embeddings_are_normalized_and_cross_lingual():
    emb = HashingMultilingualEmbeddingProvider(dimension=384)
    vecs = emb.embed_texts(
        [
            "What is the eligibility criteria and annual income limit?",
            "पात्रता और वार्षिक आय सीमा क्या है?",
            "అర్హత మరియు వార్షిక ఆదాయ పరిమితి ఎంత?",
        ]
    )
    assert vecs.shape == (3, 384)
    norms = np.linalg.norm(vecs, axis=1)
    assert np.allclose(norms, 1.0, atol=1e-5)
    # Cross-lingual similarity between EN and HI/TE should be positive due to concept projection
    assert float(np.dot(vecs[0], vecs[1])) > 0.2
    assert float(np.dot(vecs[0], vecs[2])) > 0.2


def test_rag_retrieval_citations_and_citizen_mode(sample_scheme_pdf: Path):
    processor = DocumentProcessor()
    doc = processor.process_file(str(sample_scheme_pdf), document_id="doc-rag")

    pipeline = RAGPipeline(vector_store=LocalVectorStore())
    stored_count = pipeline.ingest_document(doc, scheme_id="PM-KISAN")
    assert stored_count >= 2

    resp = pipeline.answer_question(
        ChatRequest(
            message="What is the last date for online registration?",
            language=LanguageCode.EN,
            documentId="doc-rag",
            explain_like_citizen=True,
        )
    )

    assert resp.has_sufficient_evidence is True
    assert len(resp.citations) >= 1
    assert any(c.page_number == 2 for c in resp.citations)
    assert any("pm_kisan_notification_2025.pdf" in c.source for c in resp.citations)
    assert "31-03-2025" in resp.reply
    assert len(resp.official_statements) >= 1
    assert resp.ai_explanation != ""


def test_multilingual_hindi_and_telugu_queries(sample_scheme_pdf: Path):
    doc = DocumentProcessor().process_file(str(sample_scheme_pdf), document_id="doc-ml")
    pipeline = RAGPipeline(vector_store=LocalVectorStore())
    pipeline.ingest_document(doc)

    hi_resp = pipeline.answer_question(
        ChatRequest(
            message="पात्रता और वार्षिक आय सीमा क्या है?",
            language=LanguageCode.HI,
            documentId="doc-ml",
        )
    )
    assert hi_resp.has_sufficient_evidence is True
    assert hi_resp.language == LanguageCode.HI
    assert "आधिकारिक दस्तावेज़ के कथन" in hi_resp.reply
    assert len(hi_resp.citations) >= 1

    te_resp = pipeline.answer_question(
        ChatRequest(
            message="అర్హత మరియు ఆదాయ పరిమితి ఎంత?",
            language=LanguageCode.TE,
            documentId="doc-ml",
        )
    )
    assert te_resp.has_sufficient_evidence is True
    assert te_resp.language == LanguageCode.TE
    assert "అధికారిక పత్రం ప్రకటనలు" in te_resp.reply
    assert len(te_resp.citations) >= 1


def test_missing_evidence_returns_safe_refusal(sample_scheme_pdf: Path):
    doc = DocumentProcessor().process_file(str(sample_scheme_pdf), document_id="doc-miss")
    pipeline = RAGPipeline(vector_store=LocalVectorStore())
    pipeline.ingest_document(doc)

    resp = pipeline.answer_question(
        ChatRequest(
            message="What is the quantum computing submarine tender budget in Mars?",
            language=LanguageCode.EN,
            documentId="doc-miss",
        )
    )
    assert resp.has_sufficient_evidence is False
    assert resp.citations == []
    assert "do not contain enough verified information" in resp.reply.lower()
