import crypto from 'node:crypto';
import { connect } from './db.mjs';
import { requireVars } from './env.mjs';

requireVars(['DATABASE_URL']);

const SCHEMES_URL = 'https://india-schemes.pages.dev/api/schemes.json';

async function checkDailyRelease() {
  const res = await fetch(SCHEMES_URL, {
    headers: { 'User-Agent': 'JANSAARTHI-AI/1.0' },
  });
  if (!res.ok) throw new Error(`HTTP ${res.status} checking Urbanmorph release`);
  const data = await res.json();
  const meta = data.meta || {};
  const releaseTag = meta.release || meta.snapshot || 'schemes-register-2026.12';
  const count = (data.rows || []).length;
  const releaseHash = crypto
    .createHash('sha256')
    .update(JSON.stringify({ releaseTag, count }))
    .digest('hex');

  const client = await connect();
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

    console.log(`Daily check: NEW RELEASE DETECTED (${releaseTag}, count=${count}). Run ingest-urbanmorph.mjs to sync.`);
    await client.query(
      `INSERT INTO public.scheme_sync_history (source_name, release_tag, release_hash, status, records_discovered, completed_at)
       VALUES ('urbanmorph/schemes', $1, $2, 'checked', $3, NOW())`,
      [releaseTag, releaseHash, count]
    );
  } finally {
    await client.end();
  }
}

checkDailyRelease().catch((err) => {
  console.error(err);
  process.exit(1);
});
