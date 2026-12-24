-- JANSAARTHI-AI Supabase/PostgreSQL reference schema
-- ---------------------------------------------------------------------------
-- Ownership note: canonical Supabase migrations belong to 24501A0580
-- (see docs/DATABASE_SCHEMA.md and docs/coordination/24501A0580.md).
-- This file is the backend's required-table contract, placed inside backend/
-- so it never overwrites Laptop 1's migrations. Apply these definitions via
-- the agreed Supabase migration PR before running against a live project.
--
-- `users.id` is the Supabase Auth UUID (`auth.users.id`). No independent
-- identity or password table is created. All citizen-owned tables have RLS
-- enabled with `auth.uid() = user_id` plus explicit backend ownership checks.

create extension if not exists "pgcrypto";

-- 1. User profiles (1:1 with auth.users) ------------------------------------
create table if not exists public.users (
    id uuid primary key references auth.users(id) on delete cascade,
    email varchar(160) not null unique,
    full_name varchar(120) not null,
    phone varchar(20),
    role varchar(20) not null default 'citizen' check (role in ('citizen', 'admin')),
    date_of_birth date,
    gender varchar(10) check (gender in ('male', 'female', 'other')),
    state varchar(60),
    district varchar(80),
    annual_income integer check (annual_income >= 0),
    category varchar(30) check (category in ('general', 'obc', 'sc', 'st', 'ews')),
    occupation varchar(60),
    is_student boolean,
    is_farmer boolean,
    disability_percentage numeric(5, 2) check (disability_percentage between 0 and 100),
    is_active boolean not null default true,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index if not exists users_created_at_idx on public.users (created_at desc);

-- Automatically create a profile row when Supabase Auth registers a citizen.
create or replace function public.handle_new_auth_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
    insert into public.users (id, email, full_name, phone)
    values (
        new.id,
        lower(new.email),
        coalesce(new.raw_user_meta_data->>'full_name', split_part(new.email, '@', 1)),
        new.raw_user_meta_data->>'phone'
    )
    on conflict (id) do nothing;
    return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
    after insert on auth.users
    for each row execute function public.handle_new_auth_user();

-- 2. Schemes (public read catalogue) ----------------------------------------
create table if not exists public.schemes (
    id uuid primary key default gen_random_uuid(),
    slug varchar(80) not null unique,
    name varchar(200) not null,
    description text not null default '',
    category varchar(60),
    ministry varchar(160),
    state varchar(60) not null default 'all',
    level varchar(20) check (level in ('Central', 'State', 'central', 'state')),
    benefits jsonb not null default '[]'::jsonb,
    benefit_summary text,
    eligibility_criteria jsonb not null default '{}'::jsonb,
    eligibility_rules jsonb not null default '{}'::jsonb,
    required_documents jsonb not null default '[]'::jsonb,
    application_url text,
    official_url text,
    apply_mode varchar(40),
    deadline date,
    tags jsonb not null default '[]'::jsonb,
    is_active boolean not null default true,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index if not exists schemes_active_category_idx on public.schemes (is_active, category);
create index if not exists schemes_state_idx on public.schemes (state);

-- 3. Documents (private, ownership-scoped) ----------------------------------
create table if not exists public.documents (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.users(id) on delete cascade,
    original_filename varchar(255) not null,
    stored_filename varchar(255) not null,
    storage_path text not null unique,
    file_name varchar(255),
    document_type varchar(60) not null,
    content_type varchar(80) not null,
    size_bytes bigint not null check (size_bytes > 0),
    sha256 varchar(64) not null,
    status varchar(30) not null default 'uploaded'
        check (status in ('uploaded', 'processing', 'processed', 'failed', 'verified', 'needs_review')),
    ai_metadata jsonb,
    extracted_data jsonb,
    notes text,
    version_number integer not null default 1 check (version_number >= 1),
    change_note text,
    uploaded_at timestamptz not null default now(),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index if not exists documents_user_created_idx on public.documents (user_id, created_at desc);
create index if not exists documents_user_type_idx on public.documents (user_id, document_type);
create index if not exists documents_user_status_idx on public.documents (user_id, status);

-- 3b. Document version history ----------------------------------------------
create table if not exists public.document_versions (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.users(id) on delete cascade,
    document_id uuid not null references public.documents(id) on delete cascade,
    version_number integer not null check (version_number >= 1),
    storage_path text not null,
    original_filename varchar(255) not null,
    sha256 varchar(64) not null,
    size_bytes bigint not null check (size_bytes > 0),
    content_type varchar(80) not null,
    change_note text,
    created_at timestamptz not null default now(),
    unique (document_id, version_number)
);

create index if not exists document_versions_user_idx on public.document_versions (user_id, created_at desc);

-- 4. Applications ------------------------------------------------------------
create table if not exists public.applications (
    id uuid primary key default gen_random_uuid(),
    application_number varchar(40) not null unique,
    user_id uuid not null references public.users(id) on delete cascade,
    scheme_id uuid not null references public.schemes(id),
    scheme_name varchar(200),
    status varchar(30) not null default 'draft'
        check (status in ('draft', 'submitted', 'under_review', 'documents_required', 'approved', 'rejected', 'withdrawn')),
    documents jsonb not null default '[]'::jsonb,
    form_data jsonb not null default '{}'::jsonb,
    notes text,
    timeline jsonb not null default '[]'::jsonb,
    submitted_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index if not exists applications_user_created_idx on public.applications (user_id, created_at desc);
create index if not exists applications_user_status_idx on public.applications (user_id, status);
create index if not exists applications_scheme_idx on public.applications (scheme_id);

create table if not exists public.application_history (
    id uuid primary key default gen_random_uuid(),
    application_id uuid not null references public.applications(id) on delete cascade,
    user_id uuid not null references public.users(id) on delete cascade,
    action varchar(60) not null,
    from_status varchar(30),
    to_status varchar(30),
    note text,
    changed_by uuid references public.users(id),
    changed_fields jsonb not null default '[]'::jsonb,
    created_at timestamptz not null default now()
);

create index if not exists app_history_application_idx on public.application_history (application_id, created_at);
create index if not exists app_history_user_idx on public.application_history (user_id, created_at desc);

-- 5. Eligibility assessments -------------------------------------------------
create table if not exists public.eligibility_assessments (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.users(id) on delete cascade,
    scheme_id uuid not null references public.schemes(id),
    scheme_slug varchar(80),
    scheme_name varchar(200),
    status varchar(30) not null check (status in ('eligible', 'not_eligible', 'needs_more_info')),
    eligible boolean not null,
    score numeric(5, 2) not null default 0,
    matched_criteria jsonb not null default '[]'::jsonb,
    unmet_criteria jsonb not null default '[]'::jsonb,
    missing_information jsonb not null default '[]'::jsonb,
    profile_snapshot jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now()
);

create index if not exists eligibility_user_created_idx on public.eligibility_assessments (user_id, created_at desc);
create index if not exists eligibility_user_scheme_idx on public.eligibility_assessments (user_id, scheme_id);

-- 6. Chat sessions & messages ------------------------------------------------
create table if not exists public.chat_sessions (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.users(id) on delete cascade,
    title varchar(200),
    last_message text,
    message_count integer not null default 0,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index if not exists chat_sessions_user_updated_idx on public.chat_sessions (user_id, updated_at desc);

create table if not exists public.chat_messages (
    id uuid primary key default gen_random_uuid(),
    session_id uuid not null references public.chat_sessions(id) on delete cascade,
    user_id uuid not null references public.users(id) on delete cascade,
    role varchar(20) not null check (role in ('user', 'assistant', 'system')),
    content text not null,
    language varchar(10) not null default 'en',
    provider varchar(30),
    citations jsonb not null default '[]'::jsonb,
    suggestions jsonb not null default '[]'::jsonb,
    created_at timestamptz not null default now()
);

create index if not exists chat_messages_session_idx on public.chat_messages (session_id, created_at);
create index if not exists chat_messages_user_idx on public.chat_messages (user_id, created_at desc);

-- 7. Document checklists -----------------------------------------------------
create table if not exists public.document_checklists (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.users(id) on delete cascade,
    scheme_id uuid not null references public.schemes(id),
    scheme_name varchar(200),
    application_id uuid references public.applications(id) on delete set null,
    items jsonb not null default '[]'::jsonb,
    completion_percentage numeric(5, 2) not null default 0,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index if not exists checklists_user_created_idx on public.document_checklists (user_id, created_at desc);
create index if not exists checklists_user_scheme_idx on public.document_checklists (user_id, scheme_id);

-- 8. Notifications -----------------------------------------------------------
create table if not exists public.notifications (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.users(id) on delete cascade,
    title varchar(200) not null,
    message text not null,
    type varchar(20) not null default 'info' check (type in ('info', 'success', 'warning', 'error')),
    category varchar(40),
    read boolean not null default false,
    related_entity_type varchar(40),
    related_entity_id uuid,
    created_at timestamptz not null default now(),
    read_at timestamptz
);

create index if not exists notifications_user_read_idx on public.notifications (user_id, read, created_at desc);

-- 9. Row Level Security ------------------------------------------------------
alter table public.users enable row level security;
alter table public.documents enable row level security;
alter table public.document_versions enable row level security;
alter table public.applications enable row level security;
alter table public.application_history enable row level security;
alter table public.eligibility_assessments enable row level security;
alter table public.chat_sessions enable row level security;
alter table public.chat_messages enable row level security;
alter table public.document_checklists enable row level security;
alter table public.notifications enable row level security;
alter table public.schemes enable row level security;

-- Public read-only scheme catalogue.
drop policy if exists "schemes_public_read" on public.schemes;
create policy "schemes_public_read" on public.schemes for select using (true);

-- Users table uses `id` (matching auth.uid()) rather than `user_id`.
drop policy if exists "owner_all" on public.users;
create policy "owner_all" on public.users for all to authenticated
    using (auth.uid() = id)
    with check (auth.uid() = id);

-- Every other citizen-owned table requires auth.uid() = user_id for all operations.
do $$
declare
    tbl text;
begin
    foreach tbl in array array[
        'documents', 'document_versions', 'applications',
        'application_history', 'eligibility_assessments', 'chat_sessions',
        'chat_messages', 'document_checklists', 'notifications'
    ] loop
        execute format('drop policy if exists "owner_all" on public.%I', tbl);
        execute format(
            'create policy "owner_all" on public.%I for all to authenticated using (auth.uid() = user_id) with check (auth.uid() = user_id)',
            tbl
        );
    end loop;
end $$;

-- 10. Private Storage bucket -------------------------------------------------
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
    'citizen-documents',
    'citizen-documents',
    false,
    10485760,
    array['application/pdf', 'image/jpeg', 'image/jpg', 'image/png']
)
on conflict (id) do update set public = false;

-- Object names always start with the owning auth.uid().
drop policy if exists "citizen_docs_owner_read" on storage.objects;
create policy "citizen_docs_owner_read" on storage.objects for select to authenticated
    using (bucket_id = 'citizen-documents' and (storage.foldername(name))[1] = auth.uid()::text);

drop policy if exists "citizen_docs_owner_insert" on storage.objects;
create policy "citizen_docs_owner_insert" on storage.objects for insert to authenticated
    with check (bucket_id = 'citizen-documents' and (storage.foldername(name))[1] = auth.uid()::text);

drop policy if exists "citizen_docs_owner_update" on storage.objects;
create policy "citizen_docs_owner_update" on storage.objects for update to authenticated
    using (bucket_id = 'citizen-documents' and (storage.foldername(name))[1] = auth.uid()::text);

drop policy if exists "citizen_docs_owner_delete" on storage.objects;
create policy "citizen_docs_owner_delete" on storage.objects for delete to authenticated
    using (bucket_id = 'citizen-documents' and (storage.foldername(name))[1] = auth.uid()::text);
