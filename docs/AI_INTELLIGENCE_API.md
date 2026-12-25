# AI Intelligence Layer API & Integration Specification

Owner: `24501A0581` (branch `feature/eligibility-devops`)

## 1. Environment Variables (Centralized in `ai-engine/jansaarthi_ai/config.py`)

| Variable | Default | Purpose |
| --- | --- | --- |
| `PRIMARY_LLM_PROVIDER` | `gemini` | Primary LLM (`gemini` or `groq`). |
| `GEMINI_CHAT_API_KEY` | *(required for live Gemini chat)* | Google GenAI key for chat generation. |
| `GEMINI_CHAT_MODEL` | `gemini-2.5-flash` | Configurable Gemini chat model name. |
| `GEMINI_EMBED_API_KEY` | *(required for live Gemini embeddings)* | Google GenAI key for `gemini-embedding-001`. |
| `GEMINI_EMBEDDING_MODEL` | `gemini-embedding-001` | Embedding model identifier. |
| `EMBEDDING_DIM` | `768` | Strictly enforced `768` to match Supabase `halfvec(768)`. |
| `GROQ_API_KEY` | *(optional)* | Groq API key for optional fast inference. |
| `GROQ_CHAT_MODEL` | `llama-3.3-70b-versatile` | Configurable Groq model name. |
| `SUPABASE_URL` | *(required for live pgvector)* | Supabase project URL. |
| `SUPABASE_SERVICE_ROLE_KEY` | *(required for live pgvector)* | Server-side Supabase key (never commit!). |
| `SUPABASE_DOC_CHUNKS_TABLE` | `document_chunks` | Document chunk embeddings table (`halfvec(768)`). |
| `SUPABASE_SCHEME_EMBEDDINGS_TABLE` | `scheme_embeddings` | Scheme embeddings table (`halfvec(768)`). |
| `SUPABASE_MATCH_DOCUMENTS_RPC` | `match_document_chunks` | Cosine similarity RPC for document chunks. |
| `SUPABASE_MATCH_SCHEMES_RPC` | `match_scheme_embeddings` | Cosine similarity RPC for schemes. |
| `VOICE_PROVIDER` | `browser_web_speech` | Non-blocking voice mode (`browser_web_speech` or custom STT/TTS). |
| `AI_ALLOW_OFFLINE_FALLBACK` | `true` | Enables deterministic offline fallback for local dev/tests. |

## 2. FastAPI Endpoints (`prefix=/api/ai`)

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/ai/health` | Non-secret backend status, vector count, `embedding_dim: 768`. |
| `POST` | `/api/ai/ingest` | Multipart PDF/image upload -> PyMuPDF/pdfplumber/Tesseract OCR -> 768-dim Gemini embed -> Supabase pgvector upsert. |
| `POST` | `/api/ai/documents/{document_id}/intelligence` | Extracts all 15 structured fields with page-level provenance. |
| `POST` | `/api/ai/chat` | Hybrid RAG query with citations, evidence gate, safe refusal, and 4 ELI-Citizen modes (`official`, `simple`, `step_by_step`, `practical_examples`). |
| `POST` | `/api/ai/voice` | Non-blocking EN/HI/TE voice query returning `spoken_text`, `speech_locale`, and browser Web Speech API config. |
| `POST` | `/api/ai/contradictions` | Compares >= 2 documents and classifies into `actual_contradiction`, `policy_update`, `clarification`, `different_jurisdiction`, or `different_effective_period`. |
| `POST` | `/api/ai/eligibility/simulate` | Runs Laptop 4 deterministic `EligibilityEngine` + optional `ApplicationReadinessEngine` + constrained LLM explanation (`llm_decided_eligibility: false`). |
| `POST` | `/api/ai/copilot/form-draft` | Guided form copilot gating sensitive fields behind explicit user approval (`auto_submitted: false`). |
| `POST` | `/api/ai/documents/consistency` | Preliminary name/DOB/address/expiry/scan-quality consistency check with PII masking (`is_identity_authentication: false`). |
| `POST` | `/api/ai/schemes/compare` | Compares schemes loaded from Supabase/catalog preserving unavailable & conflicting flags. |

## 3. Supabase `pgvector` Contract Expected from Laptop 1 (`24501A0580`)

No SQL migration is created on `feature/eligibility-devops` (migrations are owned by `24501A0580`). The expected schema contract is:
- Tables `document_chunks` and `scheme_embeddings` containing columns:
  `entity_id`, `parent_id`, `content_hash`, `content`, `embedding halfvec(768)`, `embedding_model`, `embedding_dim`, `task_type`, `page_number`, `language`, `metadata`.
- Cosine-similarity RPCs:
  - `match_document_chunks(query_embedding halfvec(768), match_count int, filter_document_id text, filter_scheme_id text)`
  - `match_scheme_embeddings(query_embedding halfvec(768), match_count int)`
