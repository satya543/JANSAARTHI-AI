# Jina AI Embedding Migration Report

**Branch:** `feature/frontend`  
**Owner:** `24501A0580`  
**Date:** 2026-12-24

---

## 1. Selected Model & API Configuration
- **Provider:** Jina AI (`https://api.jina.ai/v1/embeddings`)
- **Model:** `jina-embeddings-v3` (`embedding_provider = 'jina'`, `embedding_version = 'v3'`)
- **Dimensions:** `1024` (native Matryoshka output, `normalized: true`)
- **Tasks:**
  - `retrieval.passage` for indexing schemes and document chunks
  - `retrieval.query` for search queries
- **Vector Storage:** Supabase PostgreSQL `halfvec(1024)` with HNSW cosine index (`halfvec_cosine_ops`, `m = 16`, `ef_construction = 64`).
- **Search RPCs:** `public.match_schemes(halfvec(1024), ...)` and `public.match_document_chunks(halfvec(1024), ...)`.

---

## 2. Migration & Ingestion Metrics (Live Verified)
| Metric | Verified Value |
| :--- | :--- |
| Total schemes in `public.schemes` | `10,494` (10,493 Urbanmorph + 1 seed) |
| Total Jina embeddings in `public.scheme_embeddings` | `10,494` (100% coverage) |
| Obsolete Gemini embeddings remaining | `0` |
| Failed records | `0` |
| Total Jina tokens consumed | `826,575` |
| `public.scheme_embeddings` table size | `61 MB` |
| `public.idx_scheme_embeddings_hnsw` index size | `26 MB` |
| End-to-end retrieval latency (`retrieval.query` + HNSW) | `737 ms` |

---

## 3. Retrieval Verification
Query: `"financial assistance for small farmers in India"` (`task: "retrieval.query"`)
Top matches returned by `public.match_schemes`:
1. `Primary Cooperative Agriculture and Rural Development Bank: For Minor Irrigation` (`similarity: 0.6193`)
2. `Assistance to Small and Marginal Farmers towards Premium for Crop Insurance Scheme` (`similarity: 0.6159`)
3. `Assistance to Small and Marginal Farmers towards Premium for Crop Insurance Scheme` (`similarity: 0.6088`)

---

## 4. Separation of Responsibilities & Remaining Notes
- **Jina AI (`JINA_EMBEDDINGS_API_KEY`):** Exclusively handles all scheme, document chunk, and query embeddings.
- **Gemini (`GEMINI_CHAT_API_KEY`):** Exclusively handles conversational LLM responses, explanations, and multilingual RAG generation.
- **Note on `origin/feature/ai-rag` & `origin/feature/backend`:** Those branches belong to `24501A0575` and `24501A05B6` respectively and were not overwritten; their `document_chunks` / retrieval callers should target `jina-embeddings-v3` (`1024`-dim) and `match_document_chunks` when integrating.
