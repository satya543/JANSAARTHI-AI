import { connect } from './db.mjs';
import { requireVars } from './env.mjs';

requireVars(['DATABASE_URL', 'JINA_EMBEDDINGS_API_KEY']);

const JINA_URL = 'https://api.jina.ai/v1/embeddings';
const MODEL = 'jina-embeddings-v3';
const DIMS = 1024;
const BATCH_SIZE = 100;

async function jinaEmbed(texts, task = 'retrieval.passage', retries = 5) {
  for (let attempt = 1; attempt <= retries; attempt++) {
    const res = await fetch(JINA_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${process.env.JINA_EMBEDDINGS_API_KEY}`,
      },
      body: JSON.stringify({
        model: MODEL,
        task,
        dimensions: DIMS,
        normalized: true,
        input: texts.map((t) => t.slice(0, 4000)),
      }),
    });

    if (res.ok) {
      const json = await res.json();
      return {
        embeddings: (json.data || []).map((d) => d.embedding),
        tokens: json.usage?.total_tokens || 0,
      };
    }

    const body = await res.text();
    if ((res.status === 429 || res.status >= 500) && attempt < retries) {
      const waitMs = attempt * 3000;
      console.log(`   Jina HTTP ${res.status}, retrying in ${waitMs}ms...`);
      await new Promise((r) => setTimeout(r, waitMs));
      continue;
    }
    throw new Error(`Jina API HTTP ${res.status}: ${body.slice(0, 300)}`);
  }
}

async function main() {
  const client = await connect();
  let embedded = 0;
  let failed = 0;
  let totalTokens = 0;

  try {
    const pendingRes = await client.query(`
      SELECT s.id, s.name, s.ministry, s.level, s.state, s.category, s.description, s.content_hash
      FROM public.schemes s
      LEFT JOIN public.scheme_embeddings se
        ON se.scheme_id = s.id AND se.chunk_index = 0 AND se.embedding_model = $1
      WHERE se.id IS NULL OR se.content_hash <> s.content_hash
      ORDER BY s.created_at ASC
    `, [MODEL]);

    const rows = pendingRes.rows;
    console.log(`Pending schemes to embed with ${MODEL} (${DIMS}-dim): ${rows.length}`);

    for (let i = 0; i < rows.length; i += BATCH_SIZE) {
      const slice = rows.slice(i, i + BATCH_SIZE);
      const texts = slice.map(
        (s) =>
          `${s.name}. Level: ${s.level}. State: ${s.state || 'All India'}. Sector: ${s.category || 'General'}. Ministry: ${s.ministry || 'Government of India'}. ${s.description || ''}`
      );

      try {
        const { embeddings, tokens } = await jinaEmbed(texts, 'retrieval.passage');
        totalTokens += tokens;

        const schemeIds = [];
        const chunkTexts = [];
        const vectors = [];
        const hashes = [];

        for (let j = 0; j < slice.length; j++) {
          const vec = embeddings[j];
          if (!vec || vec.length !== DIMS) {
            failed++;
            continue;
          }
          schemeIds.push(slice[j].id);
          chunkTexts.push(texts[j].slice(0, 2000));
          vectors.push(`[${vec.join(',')}]`);
          hashes.push(slice[j].content_hash);
        }

        if (schemeIds.length > 0) {
          await client.query(
            `
            INSERT INTO public.scheme_embeddings (
              scheme_id, chunk_index, chunk_text, embedding,
              embedding_provider, embedding_model, embedding_version,
              embedding_dimensions, content_hash
            )
            SELECT
              t.scheme_id, 0, t.chunk_text, t.vec::halfvec(1024),
              'jina', $1, 'v3', $2, t.content_hash
            FROM UNNEST($3::uuid[], $4::text[], $5::text[], $6::text[])
              AS t(scheme_id, chunk_text, vec, content_hash)
            ON CONFLICT (scheme_id, chunk_index, embedding_model) DO UPDATE SET
              chunk_text = EXCLUDED.chunk_text,
              embedding = EXCLUDED.embedding,
              embedding_provider = 'jina',
              embedding_version = 'v3',
              embedding_dimensions = EXCLUDED.embedding_dimensions,
              content_hash = EXCLUDED.content_hash,
              generated_at = NOW()
            `,
            [MODEL, DIMS, schemeIds, chunkTexts, vectors, hashes]
          );
          embedded += schemeIds.length;
        }
      } catch (err) {
        console.error(`   Batch ${i}-${i + slice.length} error:`, err.message);
        failed += slice.length;
      }

      if ((i + BATCH_SIZE) % 1000 === 0 || i + BATCH_SIZE >= rows.length) {
        console.log(`   Progress: ${embedded}/${rows.length} embedded, ${failed} failed, ${totalTokens} tokens`);
      }
    }

    // Verify retrieval latency with task=retrieval.query
    const t0 = Date.now();
    const { embeddings: qVecs, tokens: qTokens } = await jinaEmbed(
      ['financial assistance for small farmers in India'],
      'retrieval.query'
    );
    totalTokens += qTokens;
    const qLiteral = `[${qVecs[0].join(',')}]`;
    const searchRes = await client.query(
      `SELECT slug, name, similarity FROM public.match_schemes($1::halfvec(1024), 3, NULL, NULL)`,
      [qLiteral]
    );
    const searchLatencyMs = Date.now() - t0;

    const stats = await client.query(`
      SELECT
        (SELECT count(*)::int FROM public.schemes) AS total_schemes,
        (SELECT count(*)::int FROM public.scheme_embeddings WHERE embedding_model = 'jina-embeddings-v3') AS jina_embeddings,
        (SELECT count(*)::int FROM public.scheme_embeddings WHERE embedding_model <> 'jina-embeddings-v3') AS legacy_embeddings,
        pg_size_pretty(pg_total_relation_size('public.scheme_embeddings')) AS embeddings_size,
        pg_size_pretty(pg_relation_size('public.idx_scheme_embeddings_hnsw')) AS hnsw_index_size
    `);

    await client.query(
      `
      INSERT INTO public.scheme_sync_history (
        source_name, release_tag, status,
        records_discovered, records_processed, records_embedded, records_failed,
        details, completed_at
      )
      VALUES ('jina-embeddings-v3', 'schemes-register-2026.12', 'synced', $1, $2, $3, $4, $5::jsonb, NOW())
      `,
      [
        rows.length,
        rows.length,
        embedded,
        failed,
        JSON.stringify({ totalTokens, searchLatencyMs, model: MODEL, dimensions: DIMS }),
      ]
    );

    console.log('FINAL JINA MIGRATION STATS:', {
      ...stats.rows[0],
      totalTokens,
      searchLatencyMs,
      topMatches: searchRes.rows.map((r) => ({ name: r.name, similarity: Number(r.similarity).toFixed(4) })),
    });
  } finally {
    await client.end();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
