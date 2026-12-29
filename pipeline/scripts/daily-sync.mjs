import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { connect } from './db.mjs';
import { requireVars } from './env.mjs';
import { getReleaseHash, getReleaseTag } from './release-hash.mjs';

requireVars(['DATABASE_URL']);

const SCHEMES_URL = 'https://india-schemes.pages.dev/api/schemes.json';

async function checkDailyRelease() {
  const res = await fetch(SCHEMES_URL, {
    headers: { 'User-Agent': 'JANSAARTHI-AI/1.0' },
  });
  if (!res.ok) throw new Error(`HTTP ${res.status} checking Urbanmorph release`);
  const data = await res.json();
  const releaseTag = getReleaseTag(data);
  const count = (data.rows || []).length;
  // Hash the record content, not just the row count, so edits to an existing
  // scheme are detected even when the source release metadata is unchanged.
  const releaseHash = getReleaseHash(data);

  const client = await connect();
  let needsIngest = false;
  try {
    const prev = await client.query(`
      SELECT release_tag, release_hash FROM public.scheme_sync_history
      WHERE status = 'synced'
      ORDER BY completed_at DESC LIMIT 1
    `);

    const last = prev.rows[0];
    if (last && last.release_hash === releaseHash) {
      await client.query(
        `INSERT INTO public.scheme_sync_history (source_name, release_tag, release_hash, status, records_discovered, completed_at)
         VALUES ('urbanmorph/schemes', $1, $2, 'no_change', $3, NOW())`,
        [releaseTag, releaseHash, count]
      );
      console.log(`Daily check: NO CHANGE (release=${releaseTag}, count=${count}).`);
      return;
    }

    console.log(`Daily check: NEW OR UPDATED RECORDS DETECTED (${releaseTag}, count=${count}).`);
    await client.query(
      `INSERT INTO public.scheme_sync_history (source_name, release_tag, release_hash, status, records_discovered, completed_at)
       VALUES ('urbanmorph/schemes', $1, $2, 'checked', $3, NOW())`,
      [releaseTag, releaseHash, count]
    );
    needsIngest = true;
  } finally {
    await client.end();
  }

  if (needsIngest) {
    console.log('Starting scheme upsert and Jina v3 embedding refresh...');
    execFileSync(process.execPath, [
      fileURLToPath(new URL('./ingest-urbanmorph.mjs', import.meta.url)),
      '--embed-limit=20000',
    ], { stdio: 'inherit', env: process.env });
  }
}

checkDailyRelease().catch((err) => {
  console.error(err);
  process.exit(1);
});
