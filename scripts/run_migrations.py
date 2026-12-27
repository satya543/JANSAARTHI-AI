"""Idempotent Supabase PostgreSQL migration runner.

Supports direct DATABASE_URL as well as automatic Supabase IPv4 session
pooler fallback when db.<project_ref>.supabase.co is IPv6-only on the host.
Tracks applied migrations in public.schema_migrations so re-runs are safe.

Never drops or resets tables, never disables RLS, and never prints secrets.

Usage:
    .venv/Scripts/python.exe scripts/run_migrations.py
    .venv/Scripts/python.exe scripts/run_migrations.py --dry-run
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

import psycopg
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS_DIR = ROOT / "supabase" / "migrations"

POOLER_CANDIDATES = [
    ("aws-1-eu-west-1.pooler.supabase.com", 5432),
    ("aws-0-eu-west-1.pooler.supabase.com", 5432),
    ("aws-0-ap-south-1.pooler.supabase.com", 5432),
    ("aws-1-ap-south-1.pooler.supabase.com", 5432),
    ("aws-0-ap-southeast-1.pooler.supabase.com", 5432),
    ("aws-0-us-east-1.pooler.supabase.com", 5432),
    ("aws-0-eu-central-1.pooler.supabase.com", 5432),
]

MIGRATION_FILES_ORDERED = [
    "004_v3_platform_tables.sql",
    "005_fix_documents_status.sql",
]


def load_env() -> dict[str, str]:
    env: dict[str, str] = {}
    for candidate in (ROOT / ".env", ROOT / "backend" / ".env"):
        if candidate.exists():
            for k, v in dotenv_values(candidate).items():
                if v:
                    env[k] = v
    for k in ("DATABASE_URL", "SUPABASE_URL"):
        if os.environ.get(k):
            env[k] = os.environ[k]
    return env


def extract_project_ref(supabase_url: str, db_host: str | None) -> str | None:
    if supabase_url:
        host = urlparse(supabase_url).hostname or ""
        if host.endswith(".supabase.co"):
            return host.split(".")[0]
    if db_host and db_host.startswith("db.") and db_host.endswith(".supabase.co"):
        return db_host.split(".")[1]
    return None


def connect_postgres(db_url: str, supabase_url: str) -> tuple[psycopg.Connection, str]:
    parsed = urlparse(db_url)
    user = unquote(parsed.username or "postgres")
    password = unquote(parsed.password or "")
    dbname = (parsed.path or "/postgres").lstrip("/") or "postgres"
    host = parsed.hostname or ""
    port = parsed.port or 5432

    attempts: list[tuple[str, int, str]] = [(host, port, user)]
    project_ref = extract_project_ref(supabase_url, host)
    if project_ref:
        pool_user = user if user.endswith(f".{project_ref}") else f"postgres.{project_ref}"
        for p_host, p_port in POOLER_CANDIDATES:
            attempts.append((p_host, p_port, pool_user))

    last_err: Exception | None = None
    for a_host, a_port, a_user in attempts:
        try:
            conn = psycopg.connect(
                host=a_host,
                port=a_port,
                dbname=dbname,
                user=a_user,
                password=password,
                sslmode="require",
                connect_timeout=8,
                autocommit=False,
            )
            return conn, f"{a_host}:{a_port}"
        except (psycopg.Error, OSError) as exc:
            last_err = exc
    raise RuntimeError(f"Could not connect to PostgreSQL ({type(last_err).__name__}: {last_err})")


def ensure_migrations_table(conn: psycopg.Connection) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS public.schema_migrations (
                version TEXT PRIMARY KEY,
                checksum TEXT NOT NULL,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );
            """
        )
    conn.commit()


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply pending Supabase migrations safely.")
    parser.add_argument("--dry-run", action="store_true", help="Show pending migrations without executing.")
    args = parser.parse_args()

    env = load_env()
    db_url = env.get("DATABASE_URL", "")
    supabase_url = env.get("SUPABASE_URL", "")
    if not db_url:
        print("[FAIL] DATABASE_URL is not configured in .env or backend/.env.")
        return 1

    try:
        conn, endpoint = connect_postgres(db_url, supabase_url)
    except (RuntimeError, psycopg.Error, OSError) as exc:
        print(f"[BLOCKED] {exc}")
        return 2

    print(f"[OK] Connected to PostgreSQL via {endpoint}")
    try:
        ensure_migrations_table(conn)
        with conn.cursor() as cur:
            cur.execute("SELECT version, checksum FROM public.schema_migrations")
            applied = dict(cur.fetchall())

        for filename in MIGRATION_FILES_ORDERED:
            path = MIGRATIONS_DIR / filename
            if not path.exists():
                print(f"[SKIP] Missing file: {path}")
                continue
            sql = path.read_text(encoding="utf-8")
            checksum = hashlib.sha256(sql.encode("utf-8")).hexdigest()[:16]

            if filename in applied:
                print(f"[OK] Already applied: {filename} (checksum={applied[filename]})")
                continue

            if args.dry_run:
                print(f"[PENDING] Would apply: {filename} (checksum={checksum})")
                continue

            print(f"[APPLY] Applying {filename} ...")
            try:
                with conn.cursor() as cur:
                    cur.execute(sql)
                    cur.execute(
                        "INSERT INTO public.schema_migrations (version, checksum) VALUES (%s, %s)",
                        (filename, checksum),
                    )
                conn.commit()
                print(f"[OK] Applied {filename} successfully (checksum={checksum})")
            except psycopg.Error as exc:
                conn.rollback()
                print(f"[FAIL] Migration {filename} rolled back: {type(exc).__name__}: {exc}")
                return 1

        # Verify expected 004 tables and RLS
        expected = [
            "auth_otps",
            "rate_limit_buckets",
            "form_extractions",
            "ai_usage_logs",
            "monitoring_alerts",
            "admin_audit_logs",
            "user_preferences",
        ]
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT tablename, rowsecurity
                FROM pg_tables
                WHERE schemaname = 'public' AND tablename = ANY(%s)
                ORDER BY tablename
                """,
                (expected,),
            )
            found = dict(cur.fetchall())
            cur.execute("SELECT COUNT(*) FROM public.schemes")
            schemes_count = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM public.scheme_embeddings")
            emb_count = cur.fetchone()[0]

        print("\nPost-Migration Verification:")
        for tbl in expected:
            if tbl in found:
                print(f"  [OK] {tbl:<22} rls_enabled={found[tbl]}")
            else:
                print(f"  [MISSING] {tbl}")
        print(f"  [OK] schemes={schemes_count}, scheme_embeddings={emb_count}")
        return 0 if all(t in found for t in expected) else 1
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
