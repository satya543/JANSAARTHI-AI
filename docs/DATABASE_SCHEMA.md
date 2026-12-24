# Database Schema — JANSAARTHI-AI

## 1. `users`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | UUID (PK) | Primary identifier |
| `full_name` | VARCHAR(120) | Citizen name |
| `email` | VARCHAR(160) | Unique |
| `phone` | VARCHAR(20) | Indian mobile number |
| `password_hash` | TEXT | Bcrypt/Argon2 hash |
| `state` | VARCHAR(60) | State/UT |
| `district` | VARCHAR(80) | District |
| `annual_income` | INTEGER | INR |
| `category` | VARCHAR(30) | General / OBC / SC / ST / EWS |
| `occupation` | VARCHAR(60) | Farmer / Student / MSME / Salaried / etc. |
| `preferred_language` | VARCHAR(10) | `en`, `hi`, `te` |
| `created_at` | TIMESTAMP | Default now |

## 2. `documents`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | UUID (PK) | Primary identifier |
| `user_id` | UUID (FK -> users.id) | Owner |
| `file_name` | VARCHAR(255) | Original filename |
| `document_type` | VARCHAR(60) | Aadhaar / PAN / Income / Caste / Ration / Land |
| `storage_url` | TEXT | Encrypted storage path |
| `status` | VARCHAR(30) | `verified`, `processing`, `needs_review` |
| `extracted_data` | JSONB | OCR key-value fields |
| `uploaded_at` | TIMESTAMP | Default now |

## 3. `schemes`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | UUID (PK) | Primary identifier |
| `code` | VARCHAR(40) | e.g. `PM-KISAN`, `AYUSHMAN-BHARAT` |
| `name` | VARCHAR(200) | Official scheme title |
| `ministry` | VARCHAR(160) | Central or State ministry |
| `level` | VARCHAR(20) | `Central` or `State` |
| `category` | VARCHAR(60) | Agriculture, Healthcare, Education, Housing, Women, MSME |
| `benefit_summary` | TEXT | Financial/service benefit |
| `eligibility_rules` | JSONB | Structured criteria |
| `required_documents` | JSONB | Array of required document types |
| `official_url` | TEXT | Official `.gov.in` portal URL |

## 4. `applications`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | UUID (PK) | Primary identifier |
| `reference_number` | VARCHAR(40) | Unique tracking ID (e.g., `JS-2026-00412`) |
| `user_id` | UUID (FK -> users.id) | Applicant |
| `scheme_id` | UUID (FK -> schemes.id) | Target scheme |
| `status` | VARCHAR(30) | `draft`, `submitted`, `under_review`, `approved`, `action_required` |
| `form_data` | JSONB | Submitted application payload |
| `timeline` | JSONB | Stage history with timestamps |
| `updated_at` | TIMESTAMP | Last update |
