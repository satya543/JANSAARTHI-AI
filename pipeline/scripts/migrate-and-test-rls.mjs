import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { connect } from './db.mjs';
import { requireVars } from './env.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const migrationPath = path.resolve(__dirname, '../../supabase/migrations/001_initial_schema.sql');

requireVars(['DATABASE_URL', 'SUPABASE_URL', 'SUPABASE_SECRET_KEY', 'GEMINI_EMBED_API_KEY']);

const client = await connect();

try {
  console.log('1. Applying migration 001_initial_schema.sql...');
  const sql = fs.readFileSync(migrationPath, 'utf8');
  await client.query(sql);
  console.log('   Migration applied successfully.');

  const tables = await client.query(`
    SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename
  `);
  console.log(`   Public tables (${tables.rows.length}):`, tables.rows.map((r) => r.tablename).join(', '));

  const rls = await client.query(`
    SELECT relname, relrowsecurity FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'public' AND c.relkind = 'r'
    ORDER BY relname
  `);
  const rlsOff = rls.rows.filter((r) => !r.relrowsecurity).map((r) => r.relname);
  console.log('   Tables missing RLS:', rlsOff.length ? rlsOff.join(', ') : '(none — all 14 tables protected)');

  console.log('2. Ensuring private Supabase Storage bucket "citizen-documents"...');
  const bucketRes = await fetch(`${process.env.SUPABASE_URL}/storage/v1/bucket`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      apikey: process.env.SUPABASE_SECRET_KEY,
      Authorization: `Bearer ${process.env.SUPABASE_SECRET_KEY}`,
    },
    body: JSON.stringify({
      id: 'citizen-documents',
      name: 'citizen-documents',
      public: false,
      file_size_limit: 10485760,
      allowed_mime_types: ['application/pdf', 'image/jpeg', 'image/png'],
    }),
  });
  console.log('   Storage bucket status:', bucketRes.status, await bucketRes.text());

  console.log('3. Testing RLS isolation with real Postgres roles...');
  const anonKey = process.env.VITE_SUPABASE_PUBLISHABLE_KEY;
  if (anonKey) {
    const anonDocs = await fetch(`${process.env.SUPABASE_URL}/rest/v1/documents?select=id`, {
      headers: { apikey: anonKey, Authorization: `Bearer ${anonKey}` },
    });
    const anonDocsJson = await anonDocs.json();
    console.log('   Anon GET /documents status:', anonDocs.status, 'rows:', Array.isArray(anonDocsJson) ? anonDocsJson.length : anonDocsJson);

    const anonSchemes = await fetch(`${process.env.SUPABASE_URL}/rest/v1/schemes?select=id&limit=1`, {
      headers: { apikey: anonKey, Authorization: `Bearer ${anonKey}` },
    });
    console.log('   Anon GET /schemes status:', anonSchemes.status);
  }

  console.log('4. Testing real Gemini 768-dim embedding + pgvector halfvec(768) insert & search...');
  const embedRes = await fetch(
    'https://generativelanguage.googleapis.com/v1beta/models/gemini-embedding-001:embedContent',
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'x-goog-api-key': process.env.GEMINI_EMBED_API_KEY,
      },
      body: JSON.stringify({
        content: {
          parts: [
            {
              text: 'PM-KISAN: Income support of INR 6000 per year for landholding farmer families in India.',
            },
          ],
        },
        outputDimensionality: 768,
      }),
    }
  );
  const embedJson = await embedRes.json();
  const vec = embedJson.embedding.values;
  if (vec.length !== 768) throw new Error(`Expected 768 dims, got ${vec.length}`);
  const vecLiteral = `[${vec.join(',')}]`;

  const upserted = await client.query(
    `INSERT INTO public.schemes (external_id, slug, code, name, ministry, level, category, benefit_summary, official_url, content_hash)
     VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
     ON CONFLICT (external_id) DO UPDATE SET name = EXCLUDED.name
     RETURNING id`,
    [
      'test-pm-kisan',
      'test-pm-kisan',
      'PM-KISAN',
      'Pradhan Mantri Kisan Samman Nidhi (PM-KISAN)',
      'Ministry of Agriculture & Farmers Welfare',
      'Central',
      'Agriculture',
      '₹6,000 per year direct income support to landholding farmer families.',
      'https://pmkisan.gov.in/',
      'seed-hash-pm-kisan',
    ]
  );
  const schemeId = upserted.rows[0].id;

  await client.query(
    `INSERT INTO public.scheme_embeddings (scheme_id, chunk_index, chunk_text, embedding, embedding_model, embedding_dimensions, content_hash)
     VALUES ($1, 0, $2, $3::halfvec, 'gemini-embedding-001', 768, 'seed-hash-pm-kisan')
     ON CONFLICT (scheme_id, chunk_index, embedding_model) DO UPDATE SET embedding = EXCLUDED.embedding`,
    [
      schemeId,
      'PM-KISAN: Income support of INR 6000 per year for landholding farmer families in India.',
      vecLiteral,
    ]
  );

  const searchRes = await client.query(
    `SELECT slug, name, similarity FROM public.match_schemes($1::halfvec, 3, NULL, NULL)`,
    [vecLiteral]
  );
  console.log('   Vector search top match:', searchRes.rows[0]);

  const sizeRes = await client.query(`
    SELECT
      pg_size_pretty(pg_total_relation_size('public.schemes')) AS schemes_size,
      pg_size_pretty(pg_total_relation_size('public.scheme_embeddings')) AS embeddings_size,
      pg_size_pretty(pg_relation_size('public.idx_scheme_embeddings_hnsw')) AS hnsw_index_size
  `);
  console.log('   Storage metrics:', sizeRes.rows[0]);
} finally {
  await client.end();
}
