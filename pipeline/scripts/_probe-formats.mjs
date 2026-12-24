import pg from 'pg';
import './env.mjs';

const password = new URL(process.env.DATABASE_URL).password;
const ref = 'dmnvahgyinxkbvhtkckz';
const host = 'aws-0-ap-south-1.pooler.supabase.com';

const attempts = [
  { label: 'ref-suffix user, port 6543', url: `postgresql://postgres.${ref}:${encodeURIComponent(password)}@${host}:6543/postgres` },
  { label: 'plain postgres user, port 5432', url: `postgresql://postgres:${encodeURIComponent(password)}@${host}:5432/postgres` },
  { label: 'plain postgres user, port 6543', url: `postgresql://postgres:${encodeURIComponent(password)}@${host}:6543/postgres` },
];

for (const a of attempts) {
  const client = new pg.Client({ connectionString: a.url, ssl: { rejectUnauthorized: false }, connectionTimeoutMillis: 8000 });
  try {
    await client.connect();
    console.log(`SUCCESS: ${a.label}`);
    await client.end();
    break;
  } catch (e) {
    console.log(`fail ${a.label}: ${(e.message || '').slice(0, 100)}`);
    try { await client.end(); } catch { /* ignore */ }
  }
}