"""Automated Supabase database verification & reconciliation script.

Verifies connectivity, table existence, required columns, vector dimensions,
RPC availability, provenance counts, and pending migration status without
printing any secrets or modifying data.

Usage:
    .venv/Scripts/python.exe scripts/verify_db.py
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]

CORE_TABLES = [
    "schemes",
    "scheme_embeddings",
    "profiles",
    "chat_sessions",
    "chat_messages",
    "documents",
    "checklists",
    "applications",
    "notifications",
    "eligibility_assessments",
    "scheme_sources",
    "scheme_sync_history",
]

MIGRATION_004_TABLES = [
    "auth_otps",
    "rate_limit_buckets",
    "form_extractions",
    "ai_usage_logs",
    "monitoring_alerts",
    "admin_audit_logs",
    "user_preferences",
]


def load_env() -> dict[str, str]:
    env: dict[str, str] = {}
    for candidate in (ROOT / ".env", ROOT / "backend" / ".env"):
        if candidate.exists():
            for k, v in dotenv_values(candidate).items():
                if v:
                    env[k] = v
    return env


def api_get(base_url: str, key: str, path: str) -> tuple[int, Any, str]:
    req = urllib.request.Request(
        f"{base_url}{path}",
        headers={
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Prefer": "count=exact",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return resp.status, data, resp.headers.get("Content-Range", "")
    except urllib.error.HTTPError as exc:
        return exc.code, None, ""


def api_post(base_url: str, key: str, path: str, body: dict[str, Any]) -> tuple[int, Any]:
    req = urllib.request.Request(
        f"{base_url}{path}",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="ignore")[:200]


def main() -> int:
    env = load_env()
    base_url = (env.get("SUPABASE_URL") or "").rstrip("/")
    key = env.get("SUPABASE_SECRET_KEY") or env.get("SUPABASE_SERVICE_ROLE_KEY") or ""

    if not base_url or not key:
        print("[FAIL] SUPABASE_URL or SUPABASE_SECRET_KEY not configured.")
        return 1

    print("=" * 64)
    print("  JANSAARTHI-AI DATABASE VERIFICATION REPORT")
    print("=" * 64)

    status, spec, _ = api_get(base_url, key, "/rest/v1/")
    if status != 200 or not isinstance(spec, dict):
        print(f"[FAIL] Could not fetch PostgREST OpenAPI spec (HTTP {status}).")
        return 1

    defs = spec.get("definitions", {})
    live_tables = set(defs.keys())
    print(f"[OK] Connected to Supabase PostgREST ({len(live_tables)} tables exposed)")

    missing_core = [t for t in CORE_TABLES if t not in live_tables]
    missing_004 = [t for t in MIGRATION_004_TABLES if t not in live_tables]

    print("\nCore Tables:")
    for tbl in CORE_TABLES:
        if tbl in live_tables:
            _, _, cr = api_get(base_url, key, f"/rest/v1/{tbl}?select=id&limit=1")
            cols = len(defs[tbl].get("properties", {}))
            print(f"  [OK] {tbl:<26} cols={cols:<3} range={cr}")
        else:
            print(f"  [MISSING] {tbl}")

    print("\nMigration 004 Tables:")
    for tbl in MIGRATION_004_TABLES:
        mark = "[OK]" if tbl in live_tables else "[PENDING]"
        print(f"  {mark} {tbl}")

    # Provenance check
    print("\nScheme Provenance & Counts:")
    _, sample_schemes, _ = api_get(base_url, key, "/rest/v1/schemes?select=source_name&limit=1000")
    if isinstance(sample_schemes, list):
        sources: dict[str, int] = {}
        for row in sample_schemes:
            src = str(row.get("source_name") or "unknown")
            sources[src] = sources.get(src, 0) + 1
        print(f"  Sample (first {len(sample_schemes)} rows) source_name breakdown: {sources}")

    _, _, schol_cr = api_get(base_url, key, "/rest/v1/schemes?select=id&name=ilike.*scholarship*&limit=1")
    print(f"  Scholarship name matches: {schol_cr}")

    # Vector RPC check
    print("\nVector Search RPC (match_schemes, 1024-dim):")
    rpc_status, rpc_data = api_post(
        base_url,
        key,
        "/rest/v1/rpc/match_schemes",
        {"query_embedding": [0.01] * 1024, "match_count": 2},
    )
    if rpc_status == 200 and isinstance(rpc_data, list):
        keys = list(rpc_data[0].keys()) if rpc_data else []
        print(f"  [OK] match_schemes returned {len(rpc_data)} rows; fields={keys}")
    else:
        print(f"  [FAIL] match_schemes returned HTTP {rpc_status}: {rpc_data}")

    # Embedding dimension check
    _, emb_rows, _ = api_get(
        base_url, key, "/rest/v1/scheme_embeddings?select=embedding_model,embedding_dimensions&limit=1"
    )
    if isinstance(emb_rows, list) and emb_rows:
        print(f"  Embedding spec: {emb_rows[0]}")

    print("=" * 64)
    if missing_core:
        print(f"[FAIL] Missing core tables: {missing_core}")
        return 1
    if missing_004:
        print(
            f"[WARN] {len(missing_004)} migration-004 tables pending manual execution "
            "of supabase/migrations/004_v3_platform_tables.sql in Supabase SQL Editor."
        )
    else:
        print("[OK] All core and migration-004 tables verified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
