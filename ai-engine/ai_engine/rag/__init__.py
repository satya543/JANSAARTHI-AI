"""Phase 2 & 3: RAG Pipeline (Chunking, Embeddings, Vector Store, Reranking, LLM, QA)."""

from ai_engine.rag.chunker import SemanticChunker
from ai_engine.rag.embeddings import (
    EmbeddingProvider,
    HashingMultilingualEmbeddingProvider,
    SentenceTransformerEmbeddingProvider,
    create_embedding_provider,
)
from ai_engine.rag.llm import (
    GroundedExtractiveLLM,
    LLMBackend,
    OpenAICompatibleLLM,
    create_llm_backend,
)
from ai_engine.rag.pipeline import RAGPipeline
from ai_engine.rag.reranker import HybridReranker
from ai_engine.rag.vector_store import (
    LocalVectorStore,
    MongoAtlasVectorStore,
    ScoredChunk,
    VectorStore,
    create_vector_store,
)

__all__ = [
    "EmbeddingProvider",
    "GroundedExtractiveLLM",
    "HashingMultilingualEmbeddingProvider",
    "HybridReranker",
    "LLMBackend",
    "LocalVectorStore",
    "MongoAtlasVectorStore",
    "OpenAICompatibleLLM",
    "RAGPipeline",
    "ScoredChunk",
    "SemanticChunker",
    "SentenceTransformerEmbeddingProvider",
    "VectorStore",
    "create_embedding_provider",
    "create_llm_backend",
    "create_vector_store",
]
