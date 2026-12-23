"""Configuration for the JANSAARTHI-AI engine.

All credentials and external backends are optional in local development:
- Without MONGODB_URI, the engine uses LocalVectorStore.
- Without LLM_API_KEY, the engine uses GroundedExtractiveLLM.
- Without SentenceTransformer weights, the engine uses HashingMultilingualEmbeddingProvider.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class AIEngineConfig:
    """Runtime configuration loaded from environment variables."""

    ai_port: int = int(os.getenv("AI_PORT", "8000"))
    upload_max_size_mb: int = int(os.getenv("UPLOAD_MAX_SIZE_MB", "10"))
    ocr_engine: str = os.getenv("OCR_ENGINE", "tesseract").lower()
    tesseract_lang: str = os.getenv("TESSERACT_LANG", "eng+hin+tel")

    # Embedding & Chunking
    embedding_backend: str = os.getenv("EMBEDDING_BACKEND", "auto").lower()
    embedding_model_name: str = os.getenv(
        "EMBEDDING_MODEL_NAME",
        "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    )
    embedding_dim: int = int(os.getenv("EMBEDDING_DIM", "384"))
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "700"))
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "120"))

    # Vector Store (MongoDB Atlas Vector Search or local fallback)
    vector_store_backend: str = os.getenv("VECTOR_STORE_BACKEND", "auto").lower()
    mongodb_uri: str = os.getenv("MONGODB_URI", "")
    mongodb_db: str = os.getenv("MONGODB_DB", "jansaarthi_ai")
    mongodb_collection: str = os.getenv("MONGODB_COLLECTION", "document_chunks")
    mongodb_vector_index: str = os.getenv("MONGODB_VECTOR_INDEX", "vector_index")
    local_vector_store_path: str = os.getenv("LOCAL_VECTOR_STORE_PATH", "")

    # LLM Backend (OpenAI-compatible or local grounded extractive fallback)
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
    llm_base_url: str = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
    llm_model: str = os.getenv("LLM_MODEL", "gpt-4o-mini")

    # Retrieval thresholds
    top_k_retrieve: int = int(os.getenv("TOP_K_RETRIEVE", "12"))
    top_k_rerank: int = int(os.getenv("TOP_K_RERANK", "5"))
    min_relevance_score: float = float(os.getenv("MIN_RELEVANCE_SCORE", "0.14"))

    supported_extensions: tuple = field(
        default_factory=lambda: (".pdf", ".png", ".jpg", ".jpeg")
    )

    @property
    def max_upload_bytes(self) -> int:
        return self.upload_max_size_mb * 1024 * 1024

    @property
    def has_llm_credentials(self) -> bool:
        return bool(
            self.llm_api_key
            and not self.llm_api_key.startswith("replace_with_")
        )

    @property
    def has_mongodb_credentials(self) -> bool:
        return bool(self.mongodb_uri and "mongodb" in self.mongodb_uri)


def get_config() -> AIEngineConfig:
    """Return a fresh AIEngineConfig from the current environment."""
    return AIEngineConfig()
