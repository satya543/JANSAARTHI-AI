"""Centralized runtime configuration for the JANSAARTHI-AI intelligence layer.

All model names, API keys, embedding dimensions, and Supabase pgvector settings
are defined here so no module hardcodes provider configuration.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field


def _is_real_secret(value: str) -> bool:
    """Return False for empty or placeholder secret values."""
    cleaned = value.strip()
    if not cleaned:
        return False
    lower = cleaned.lower()
    return not any(
        marker in lower
        for marker in ("replace_with_", "your_api_key", "changeme", "placeholder")
    )


def mask_secret(value: str) -> str:
    """Safely mask a secret for diagnostics without leaking key material."""
    if not value:
        return ""
    if len(value) <= 8:
        return "***"
    return f"{value[:4]}...{value[-4:]}"


@dataclass(frozen=True)
class AIConfig:
    """Centralized immutable configuration loaded from environment variables."""

    # LLM providers (Gemini primary, Groq optional alternative)
    primary_llm_provider: str = field(
        default_factory=lambda: os.getenv("PRIMARY_LLM_PROVIDER", "gemini").lower()
    )
    gemini_chat_api_key: str = field(
        default_factory=lambda: os.getenv("GEMINI_CHAT_API_KEY", "")
    )
    gemini_chat_model: str = field(
        default_factory=lambda: os.getenv("GEMINI_CHAT_MODEL", "gemini-flash-lite-latest")
    )
    groq_api_key: str = field(default_factory=lambda: os.getenv("GROQ_API_KEY", ""))
    groq_chat_model: str = field(
        default_factory=lambda: os.getenv("GROQ_CHAT_MODEL", "llama-3.3-70b-versatile")
    )

    # Embedding provider (Jina Embeddings v3 at 1024 dims -> Supabase halfvec(1024))
    jina_api_key: str = field(
        default_factory=lambda: (
            os.getenv("JINA_API_KEY") or os.getenv("JINA_EMBEDDINGS_API_KEY") or ""
        )
    )
    jina_api_url: str = field(
        default_factory=lambda: os.getenv(
            "JINA_API_URL", "https://api.jina.ai/v1/embeddings"
        )
    )
    embedding_model: str = field(
        default_factory=lambda: os.getenv("JINA_EMBEDDING_MODEL", "jina-embeddings-v3")
    )
    embedding_dim: int = field(
        default_factory=lambda: int(os.getenv("EMBEDDING_DIM", "1024"))
    )
    embedding_vector_type: str = "halfvec(1024)"
    embedding_batch_size: int = field(
        default_factory=lambda: int(os.getenv("EMBEDDING_BATCH_SIZE", "32"))
    )
    embedding_max_retries: int = field(
        default_factory=lambda: int(os.getenv("EMBEDDING_MAX_RETRIES", "3"))
    )
    embedding_requests_per_second: float = field(
        default_factory=lambda: float(os.getenv("EMBEDDING_RPS", "5.0"))
    )
    embedding_cache_path: str = field(
        default_factory=lambda: os.getenv("EMBEDDING_CACHE_PATH", "")
    )
    allow_offline_fallback: bool = field(
        default_factory=lambda: os.getenv("AI_ALLOW_OFFLINE_FALLBACK", "true").lower()
        in {"1", "true", "yes"}
    )

    # Supabase PostgreSQL + pgvector (schema owned by Laptop 1 / DB access coordinated with Laptop 2)
    supabase_url: str = field(default_factory=lambda: os.getenv("SUPABASE_URL", ""))
    supabase_service_role_key: str = field(
        default_factory=lambda: (
            os.getenv("SUPABASE_SERVICE_ROLE_KEY")
            or os.getenv("SUPABASE_SECRET_KEY")
            or ""
        )
    )
    supabase_anon_key: str = field(
        default_factory=lambda: (
            os.getenv("SUPABASE_ANON_KEY")
            or os.getenv("SUPABASE_PUBLISHABLE_KEY")
            or os.getenv("VITE_SUPABASE_PUBLISHABLE_KEY")
            or ""
        )
    )
    supabase_doc_chunks_table: str = field(
        default_factory=lambda: os.getenv("SUPABASE_DOC_CHUNKS_TABLE", "document_chunks")
    )
    supabase_scheme_embeddings_table: str = field(
        default_factory=lambda: os.getenv(
            "SUPABASE_SCHEME_EMBEDDINGS_TABLE", "scheme_embeddings"
        )
    )
    supabase_schemes_table: str = field(
        default_factory=lambda: os.getenv("SUPABASE_SCHEMES_TABLE", "schemes")
    )
    supabase_match_documents_rpc: str = field(
        default_factory=lambda: os.getenv(
            "SUPABASE_MATCH_DOCUMENTS_RPC", "match_document_chunks"
        )
    )
    supabase_match_schemes_rpc: str = field(
        default_factory=lambda: os.getenv(
            "SUPABASE_MATCH_SCHEMES_RPC", "match_schemes"
        )
    )

    # Document ingestion & OCR
    ocr_service_url: str = field(
        default_factory=lambda: os.getenv("OCR_SERVICE_URL", "")
    )
    upload_max_size_mb: int = field(
        default_factory=lambda: int(os.getenv("UPLOAD_MAX_SIZE_MB", "10"))
    )
    tesseract_lang: str = field(
        default_factory=lambda: os.getenv("TESSERACT_LANG", "eng+hin+tel")
    )
    ocr_dpi: int = field(default_factory=lambda: int(os.getenv("OCR_DPI", "200")))
    chunk_size: int = field(default_factory=lambda: int(os.getenv("CHUNK_SIZE", "700")))
    chunk_overlap: int = field(
        default_factory=lambda: int(os.getenv("CHUNK_OVERLAP", "120"))
    )

    # Retrieval & evidence gating
    top_k_retrieve: int = field(
        default_factory=lambda: int(os.getenv("TOP_K_RETRIEVE", "12"))
    )
    top_k_rerank: int = field(default_factory=lambda: int(os.getenv("TOP_K_RERANK", "5")))
    min_evidence_score: float = field(
        default_factory=lambda: float(os.getenv("MIN_EVIDENCE_SCORE", "0.18"))
    )
    dense_weight: float = field(
        default_factory=lambda: float(os.getenv("HYBRID_DENSE_WEIGHT", "0.65"))
    )
    lexical_weight: float = field(
        default_factory=lambda: float(os.getenv("HYBRID_LEXICAL_WEIGHT", "0.35"))
    )

    # Voice settings (non-blocking optional providers; browser Web Speech supported by default)
    voice_provider: str = field(
        default_factory=lambda: os.getenv("VOICE_PROVIDER", "browser_web_speech").lower()
    )
    request_timeout_seconds: float = field(
        default_factory=lambda: float(os.getenv("AI_REQUEST_TIMEOUT_SECONDS", "30.0"))
    )

    def __post_init__(self) -> None:
        if self.embedding_dim != 1024:
            raise ValueError(
                f"EMBEDDING_DIM must be 1024 to match Supabase halfvec(1024) schema (jina-embeddings-v3); got {self.embedding_dim}."
            )

    @property
    def max_upload_bytes(self) -> int:
        return self.upload_max_size_mb * 1024 * 1024

    @property
    def has_gemini_chat(self) -> bool:
        return _is_real_secret(self.gemini_chat_api_key)

    @property
    def has_jina_embed(self) -> bool:
        return _is_real_secret(self.jina_api_key)

    @property
    def has_groq(self) -> bool:
        return _is_real_secret(self.groq_api_key)

    @property
    def has_supabase(self) -> bool:
        key = self.supabase_service_role_key or self.supabase_anon_key
        return bool(self.supabase_url.startswith("http") and _is_real_secret(key))

    @property
    def supabase_key(self) -> str:
        return self.supabase_service_role_key or self.supabase_anon_key

    def safe_summary(self) -> dict[str, object]:
        """Return non-sensitive diagnostic summary of configured backends."""
        return {
            "primary_llm_provider": self.primary_llm_provider,
            "gemini_chat_model": self.gemini_chat_model,
            "gemini_chat_configured": self.has_gemini_chat,
            "gemini_chat_key": mask_secret(self.gemini_chat_api_key) if self.has_gemini_chat else "",
            "groq_chat_model": self.groq_chat_model,
            "groq_configured": self.has_groq,
            "embedding_model": self.embedding_model,
            "embedding_dim": self.embedding_dim,
            "embedding_vector_type": self.embedding_vector_type,
            "jina_embed_configured": self.has_jina_embed,
            "ocr_service_configured": bool(self.ocr_service_url.startswith("http")),
            "supabase_configured": self.has_supabase,
            "voice_provider": self.voice_provider,
        }


def get_ai_config() -> AIConfig:
    """Load a fresh `AIConfig` snapshot from environment variables."""
    return AIConfig()
