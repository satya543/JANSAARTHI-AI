# JANSAARTHI-AI V5.2 — Live Database Schema Audit

Inspected live Supabase PostgREST OpenAPI definitions on `https://dmnvahgyinxkbvhtkckz.supabase.co/rest/v1/`:

| Table | Verified Live Columns | Gateway / Service Alignment |
| :--- | :--- | :--- |
| `schemes` | `id, external_id, slug, code, name, ministry, level, state, category, benefit_summary, description, eligibility_rules, required_documents, official_url, source_name, source_url, license_attribution, content_hash, missing_fields, conflicting_sources, published_at, source_updated_at, created_at, updated_at` | `SchemeOut` coerces `null` `description`/`category`/`state`/`slug` and string `required_documents`; `SchemeRepository` filters only on verified columns. |
| `scheme_embeddings` | `id, scheme_id, chunk_index, chunk_text, embedding, embedding_model, embedding_dimensions, content_hash, generated_at, embedding_provider, embedding_version` | `10,494` rows, `halfvec(1024)` Jina v3 vectors; `match_schemes` RPC verified live. |
| `profiles` | `id, full_name, email, phone, state, district, annual_income, category, occupation, preferred_language, created_at, updated_at` | `UserOut` and `ProfileUpdateRequest` normalize `category`/`gender` case. |
| `eligibility_assessments` | `id, user_id, input_profile, matched_schemes, created_at` | `EligibilityService` stores single row with `input_profile` + `matched_schemes` JSONB and unpacks for API responses. |
| `chat_sessions` | `id, user_id, title, language, scheme_id, document_id, created_at, updated_at` | `SupabaseTable` filters writes to live columns; `ChatService.history` enriches `last_message` & `message_count`. |
| `chat_messages` | `id, session_id, user_id, role, content, citations, created_at` | `SupabaseTable` filters writes to live columns; `citations` persisted as JSONB. |
| `documents` | `id, user_id, file_name, document_type, mime_type, file_size_bytes, storage_bucket, storage_path, status, extracted_data, notes, uploaded_at, updated_at` | `SupabaseTable` maps `created_at` sort/filter -> `uploaded_at`. |
| `checklists` | `id, user_id, scheme_id, scheme_name, items, updated_at` | `SupabaseTable` maps `created_at` -> `updated_at`; `ChecklistService` computes `completion_percentage`. |
| `applications` | `id, reference_number, user_id, scheme_id, scheme_name, status, form_data, attached_document_ids, timeline, submitted_at, updated_at` | `SupabaseTable` maps `application_number` -> `reference_number`, `documents` -> `attached_document_ids`, `created_at` -> `updated_at`; `timeline` stored on row. |
| `notifications` | `id, user_id, title, body, is_read, created_at` | `SupabaseTable` maps `read` -> `is_read`, `message` -> `body`. |
