-- JANSAARTHI-AI V7.1: Allow backend DocumentStatus values ('uploaded', 'processed')
-- alongside existing values ('processing', 'verified', 'needs_review', 'failed')
-- in public.documents.status.

ALTER TABLE public.documents
  DROP CONSTRAINT IF EXISTS documents_status_check;

ALTER TABLE public.documents
  ADD CONSTRAINT documents_status_check
  CHECK (status IN ('uploaded', 'processing', 'processed', 'verified', 'needs_review', 'failed'));
