import crypto from 'node:crypto';
import { connect } from './db.mjs';
import { requireVars } from './env.mjs';
import { getReleaseHash, getReleaseTag } from './release-hash.mjs';

requireVars(['DATABASE_URL', 'JINA_EMBEDDINGS_API_KEY']);

const SCHEMES_URL = 'https://india-schemes.pages.dev/api/schemes.json';
const EMBED_URL = 'https://api.jina.ai/v1/embeddings';

const args = process.argv.slice(2);
const embedLimitArg = args.find((a) => a.startsWith('--embed-limit='));
const EMBED_LIMIT = embedLimitArg ? Number(embedLimitArg.split('=')[1]) : 1000;

function sha256(obj) {
  return crypto.createHash('sha256').update(JSON.stringify(obj)).digest('hex');
}

function normalizeLevel(raw) {
  const s = (raw || '').toLowerCase();
  if (s.includes('central')) return 'Central';
  if (s.includes('ut') && !s.includes('state')) return 'UT';
  if (s.includes('state')) return 'State';
  return 'Unknown';
}

async function batchEmbed(texts, retries = 3) {
  for (let attempt = 1; attempt <= retries; attempt++) {
    const res = await fetch(EMBED_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${process.env.JINA_EMBEDDINGS_API_KEY}`,
      },
      body: JSON.stringify({
        model: 'jina-embeddings-v3',
        task: 'retrieval.passage',
        dimensions: 1024,
        normalized: true,
        input: texts.map((t) => t.slice(0, 4000)),
      }),
    });

    if (res.ok) {
      const json = await res.json();
      return (json.data || []).map((e) => e.embedding);
    }

    const body = await res.text();
    if (res.status === 429 && attempt < retries) {
      const waitMs = attempt * 4000;
      console.log(`   Rate limited (429), retrying in ${waitMs}ms...`);
      await new Promise((r) => setTimeout(r, waitMs));
      continue;
    }
    throw new Error(`Jina Embeddings HTTP ${res.status}: ${body.slice(0, 300)}`);
  }
}

async function main() {
  console.log('1. Fetching Urbanmorph Schemes Register...');
  const res = await fetch(SCHEMES_URL, {
    headers: { 'User-Agent': 'JANSAARTHI-AI/1.0' },
  });
  if (!res.ok) throw new Error(`HTTP ${res.status} fetching ${SCHEMES_URL}`);
  const data = await res.json();

  const fields = data.fields || [];
  const rows = data.rows || [];
  const meta = data.meta || {};
  const releaseTag = getReleaseTag(data);
  const releaseHash = getReleaseHash(data);

  console.log(`   Discovered ${rows.length} schemes (release: ${releaseTag}).`);

  const idx = Object.fromEntries(fields.map((f, i) => [f, i]));
  const seen = new Set();
  const normalized = [];
  let skipped = 0;

  for (const row of rows) {
    const extId = String(row[idx.id] || '').trim();
    const name = String(row[idx.name] || '').trim();
    if (!extId || !name || seen.has(extId)) {
      skipped++;
      continue;
    }
    seen.add(extId);

    const states = Array.isArray(row[idx.states]) ? row[idx.states] : [];
    const stateStr = states.length ? states.join(', ') : null;
    const level = normalizeLevel(row[idx.level]);
    const sector = row[idx.sector] ? String(row[idx.sector]).slice(0, 120) : null;
    const ministry = row[idx.ministry] ? String(row[idx.ministry]) : null;
    const brief = row[idx.brief] ? String(row[idx.brief]) : null;
    const url = row[idx.url] ? String(row[idx.url]) : `https://india-schemes.pages.dev/scheme/${extId}`;
    const gaps = Array.isArray(row[idx.gaps]) ? row[idx.gaps] : [];
    const sources = Array.isArray(row[idx.sources]) ? row[idx.sources] : ['urbanmorph'];

    const contentHash = sha256({ extId, name, level, stateStr, sector, ministry, brief, url });
    normalized.push({
      extId,
      slug: extId,
      name,
      ministry,
      level,
      stateStr,
      sector,
      brief,
      url,
      gaps,
      sources,
      contentHash,
      raw: {
        audience: row[idx.audience],
        beneficiaries: row[idx.beneficiaries],
        budget_cr: row[idx.budget_cr],
        on_myscheme: row[idx.on_myscheme],
        checks_passed: row[idx.checks_passed],
        checks_total: row[idx.checks_total],
      },
    });
  }

  const client = await connect();
  let inserted = 0;
  let updated = 0;
  let failed = 0;
  let embedded = 0;

  try {
    console.log(`2. Upserting ${normalized.length} normalized schemes into Supabase...`);
    const CHUNK = 500;
    for (let i = 0; i < normalized.length; i += CHUNK) {
      const batch = normalized.slice(i, i + CHUNK);
      const extIds = batch.map((b) => b.extId);
      const slugs = batch.map((b) => b.slug);
      const names = batch.map((b) => b.name);
      const ministries = batch.map((b) => b.ministry);
      const levels = batch.map((b) => b.level);
      const states = batch.map((b) => b.stateStr);
      const categories = batch.map((b) => b.sector);
      const briefs = batch.map((b) => b.brief);
      const urls = batch.map((b) => b.url);
      const hashes = batch.map((b) => b.contentHash);
      const gapsJson = batch.map((b) => JSON.stringify(b.gaps));

      const q = await client.query(
        `
        INSERT INTO public.schemes (
          external_id, slug, name, ministry, level, state, category,
          benefit_summary, description, source_name, source_url,
          license_attribution, content_hash, missing_fields
        )
        SELECT
          t.ext_id, t.slug, t.name, t.ministry, t.level, t.state, t.category,
          LEFT(t.brief, 400), t.brief, 'urbanmorph/schemes', t.url,
          'urbanmorph/schemes (CC/Open Register)', t.content_hash, t.missing_fields::jsonb
        FROM UNNEST(
          $1::text[], $2::text[], $3::text[], $4::text[], $5::varchar[],
          $6::text[], $7::varchar[], $8::text[], $9::text[], $10::text[], $11::text[]
        ) AS t(ext_id, slug, name, ministry, level, state, category, brief, url, content_hash, missing_fields)
        ON CONFLICT (external_id) DO UPDATE SET
          name = EXCLUDED.name,
          ministry = EXCLUDED.ministry,
          level = EXCLUDED.level,
          state = EXCLUDED.state,
          category = EXCLUDED.category,
          benefit_summary = EXCLUDED.benefit_summary,
          description = EXCLUDED.description,
          source_url = EXCLUDED.source_url,
          content_hash = EXCLUDED.content_hash,
          missing_fields = EXCLUDED.missing_fields,
          updated_at = NOW()
        RETURNING (xmax = 0) AS is_insert
        `,
        [extIds, slugs, names, ministries, levels, states, categories, briefs, urls, hashes, gapsJson]
      );

      for (const r of q.rows) {
        if (r.is_insert) inserted++;
        else updated++;
      }
      if ((i + CHUNK) % 2500 === 0 || i + CHUNK >= normalized.length) {
        console.log(`   Upserted ${Math.min(i + CHUNK, normalized.length)}/${normalized.length}...`);
      }
    }

    console.log(`3. Generating Jina 1024-dim embeddings (limit=${EMBED_LIMIT}) for unembedded/changed schemes...`);
    const toEmbed = await client.query(
      `
      SELECT s.id, s.name, s.ministry, s.level, s.state, s.category, s.description, s.content_hash
      FROM public.schemes s
      LEFT JOIN public.scheme_embeddings se
        ON se.scheme_id = s.id AND se.chunk_index = 0 AND se.embedding_model = 'jina-embeddings-v3'
      WHERE se.id IS NULL OR se.content_hash <> s.content_hash
      ORDER BY s.created_at ASC
      LIMIT $1
      `,
      [EMBED_LIMIT]
    );

    const EMBED_BATCH = 50;
    for (let i = 0; i < toEmbed.rows.length; i += EMBED_BATCH) {
      const slice = toEmbed.rows.slice(i, i + EMBED_BATCH);
      const texts = slice.map(
        (s) =>
          `${s.name}. Level: ${s.level}. State: ${s.state || 'All India'}. Sector: ${s.category || 'General'}. Ministry: ${s.ministry || 'Government of India'}. ${s.description || ''}`
      );
      try {
        const vectors = await batchEmbed(texts);
        for (let j = 0; j < slice.length; j++) {
          const vec = vectors[j];
          if (!vec || vec.length !== 1024) {
            failed++;
            continue;
          }
          await client.query(
            `
            INSERT INTO public.scheme_embeddings (
              scheme_id, chunk_index, chunk_text, embedding,
              embedding_provider, embedding_model, embedding_version,
              embedding_dimensions, content_hash
            )
            VALUES ($1, 0, $2, $3::halfvec(1024), 'jina', 'jina-embeddings-v3', 'v3', 1024, $4)
            ON CONFLICT (scheme_id, chunk_index, embedding_model) DO UPDATE SET
              chunk_text = EXCLUDED.chunk_text,
              embedding = EXCLUDED.embedding,
              embedding_provider = 'jina',
              embedding_version = 'v3',
              content_hash = EXCLUDED.content_hash,
              generated_at = NOW()
            `,
            [slice[j].id, texts[j].slice(0, 2000), `[${vec.join(',')}]`, slice[j].content_hash]
          );
          embedded++;
        }
      } catch (err) {
        console.error('   Batch embed error:', err.message);
        failed += slice.length;
      }
      if ((i + EMBED_BATCH) % 200 === 0 || i + EMBED_BATCH >= toEmbed.rows.length) {
        console.log(`   Embedded ${embedded}/${toEmbed.rows.length}...`);
      }
    }

    await client.query(
      `
      INSERT INTO public.scheme_sync_history (
        source_name, release_tag, release_hash, status,
        records_discovered, records_processed, records_inserted,
        records_updated, records_skipped, records_failed, records_embedded,
        completed_at
      )
      VALUES ('urbanmorph/schemes', $1, $2, 'synced', $3, $4, $5, $6, $7, $8, $9, NOW())
      `,
      [releaseTag, releaseHash, rows.length, normalized.length, inserted, updated, skipped, failed, embedded]
    );

    const totals = await client.query(`
      SELECT
        (SELECT count(*)::int FROM public.schemes) AS total_schemes,
        (SELECT count(*)::int FROM public.scheme_embeddings) AS total_embeddings,
        pg_size_pretty(pg_total_relation_size('public.schemes')) AS schemes_size,
        pg_size_pretty(pg_total_relation_size('public.scheme_embeddings')) AS embeddings_size,
        pg_size_pretty(pg_relation_size('public.idx_scheme_embeddings_hnsw')) AS hnsw_index_size
    `);
    console.log('4. Final DB & Storage Summary:', totals.rows[0]);
  } finally {
    await client.end();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
