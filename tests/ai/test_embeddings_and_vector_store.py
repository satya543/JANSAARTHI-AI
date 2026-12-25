"""Tests for Jina Embeddings v3 (1024-dim) engine and Supabase pgvector adapter."""

from __future__ import annotations

import json

import httpx
import pytest
from jansaarthi_ai.config import AIConfig
from jansaarthi_ai.embeddings import JinaEmbeddingService
from jansaarthi_ai.schemas import EmbeddingRecord, EmbeddingTaskType
from jansaarthi_ai.vector_store import (
    InMemoryPgVectorMirror,
    SupabasePgVectorStore,
    cosine_similarity,
    format_halfvec_literal,
)

from tests.ai.conftest import FakeJinaEmbedClient


def test_jina_embedding_requests_1024_dim_task_types_and_caches(tmp_path):
    cache_file = tmp_path / "embed_cache.json"
    fake_client = FakeJinaEmbedClient()
    cfg = AIConfig(
        jina_api_key="jina_test_key_real_enough",
        embedding_batch_size=2,
        embedding_requests_per_second=0.0,
        embedding_cache_path=str(cache_file),
    )
    service = JinaEmbeddingService(config=cfg, client_override=fake_client, sleep_fn=lambda _: None)

    docs = service.embed_documents(["Doc A income limit", "Doc B age rule", "Doc C deadline"])
    assert len(docs) == 3
    assert all(d.dimensions == 1024 for d in docs)
    assert all(d.model == "jina-embeddings-v3" for d in docs)
    assert all(d.task_type == EmbeddingTaskType.RETRIEVAL_DOCUMENT for d in docs)
    assert all(not d.cached for d in docs)
    assert len(fake_client.calls) == 2  # batch size 2 -> [2, 1]
    assert fake_client.calls[0]["json"]["dimensions"] == 1024
    assert fake_client.calls[0]["json"]["normalized"] is True
    assert fake_client.calls[0]["json"]["task"] == "retrieval.passage"

    # Second call hits cache -> no extra remote call
    cached_doc = service.embed_document("Doc A income limit")
    assert cached_doc.cached is True
    assert len(fake_client.calls) == 2
    assert cache_file.exists()

    # Query embedding uses retrieval.query
    q = service.embed_query("What is the income limit?")
    assert q.dimensions == 1024
    assert q.task_type == EmbeddingTaskType.RETRIEVAL_QUERY
    assert fake_client.calls[-1]["json"]["task"] == "retrieval.query"


def test_jina_embedding_retry_handling():
    fake_client = FakeJinaEmbedClient(fail_times=2)
    sleeps: list[float] = []
    cfg = AIConfig(
        jina_api_key="jina_test_key_real_enough",
        embedding_max_retries=3,
        embedding_requests_per_second=0.0,
    )
    service = JinaEmbeddingService(config=cfg, client_override=fake_client, sleep_fn=sleeps.append)
    res = service.embed_query("retry check")
    assert res.dimensions == 1024
    assert len(fake_client.calls) == 3
    assert len(sleeps) == 2


def test_in_memory_pgvector_mirror_prevents_duplicates_and_ranks_cosine():
    store = InMemoryPgVectorMirror(expected_dim=1024)
    v1 = [1.0] + [0.0] * 1023
    v2 = [0.0, 1.0] + [0.0] * 1022

    rec1 = EmbeddingRecord(
        entity_type="scheme",
        entity_id="scheme-s1",
        parent_id="s1",
        content_hash="hash-1",
        text="Scholarship scheme",
        embedding=v1,
        embedding_model="jina-embeddings-v3",
        embedding_dim=1024,
        task_type=EmbeddingTaskType.RETRIEVAL_DOCUMENT,
    )
    rec2 = rec1.model_copy(
        update={"entity_id": "scheme-s2", "parent_id": "s2", "content_hash": "hash-2", "embedding": v2}
    )

    assert store.upsert_embeddings([rec1, rec2]) == 2
    assert store.upsert_embeddings([rec1]) == 0  # Duplicate prevented!
    assert store.count() == 2

    hits = store.search_schemes(query_embedding=v1, top_k=2)
    assert hits[0].parent_id == "s1"
    assert hits[0].similarity == pytest.approx(1.0)
    assert cosine_similarity(v1, v2) == pytest.approx(0.0)


def test_supabase_pgvector_store_uses_halfvec_1024_and_rpc():
    requests_seen: list[tuple[str, str, dict | None]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode()) if request.content else None
        requests_seen.append((request.method, request.url.path, body))
        if request.method == "GET":
            return httpx.Response(200, json=[])
        if request.url.path.endswith("/rpc/match_document_chunks"):
            return httpx.Response(
                200,
                json=[
                    {
                        "entity_id": "c-1",
                        "parent_id": "doc-1",
                        "content": "Income ceiling Rs. 2,50,000",
                        "similarity": 0.91,
                        "page_number": 2,
                        "language": "en",
                        "metadata": {"title": "NSP Guidelines"},
                    }
                ],
            )
        return httpx.Response(201, json=[])

    cfg = AIConfig(
        supabase_url="https://example-project.supabase.co",
        supabase_service_role_key="service-role-secret-123456",
    )
    client = httpx.Client(transport=httpx.MockTransport(handler))
    store = SupabasePgVectorStore(config=cfg, http_client=client)

    vec = [0.1] * 1024
    rec = EmbeddingRecord(
        entity_type="document_chunk",
        entity_id="c-1",
        parent_id="doc-1",
        content_hash="abc123",
        text="Income ceiling Rs. 2,50,000",
        embedding=vec,
        embedding_model="jina-embeddings-v3",
        embedding_dim=1024,
        task_type=EmbeddingTaskType.RETRIEVAL_DOCUMENT,
        page_number=2,
    )
    assert store.upsert_embeddings([rec]) == 1
    assert format_halfvec_literal(vec).startswith("[0.100000,")

    matches = store.search_document_chunks(query_embedding=vec, top_k=5, document_id="doc-1")
    assert len(matches) == 1
    assert matches[0].page_number == 2
    assert matches[0].similarity == pytest.approx(0.91)
    assert any(path.endswith("/rpc/match_document_chunks") for _, path, _ in requests_seen)
