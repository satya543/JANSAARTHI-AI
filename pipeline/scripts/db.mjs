import pg from 'pg';
import { requireVars } from './env.mjs';

export function resolveDatabaseUrl() {
  const raw = process.env.DATABASE_URL;
  if (!raw) return null;
  const u = new URL(raw);
  const m = u.hostname.match(/^db\.([a-z0-9]+)\.supabase\.co$/i);
  if (m) {
    const ref = m[1];
    const region = process.env.SUPABASE_DB_REGION || 'eu-west-1';
    const cluster = process.env.SUPABASE_DB_POOLER_CLUSTER || 'aws-1';
    const port = process.env.SUPABASE_DB_PORT || '5432';
    u.hostname = `${cluster}-${region}.pooler.supabase.com`;
    u.port = port;
    u.pathname = '/postgres';
    u.username = `postgres.${ref}`;
  }
  return u.toString();
}

export async function connect() {
  requireVars(['DATABASE_URL']);
  const client = new pg.Client({
    connectionString: resolveDatabaseUrl(),
    ssl: { rejectUnauthorized: false },
  });
  await client.connect();
  return client;
}