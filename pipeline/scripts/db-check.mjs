import { connect } from './db.mjs';

const client = await connect();

try {

  const version = await client.query('SELECT version()');
  console.log('PostgreSQL:', version.rows[0].version.split(' on ')[0]);

  const ext = await client.query(`
    SELECT extname, extversion FROM pg_extension ORDER BY extname
  `);
  console.log('Installed extensions:', ext.rows.map((r) => `${r.extname} ${r.extversion}`).join(', ') || '(none)');

  const vectorAvail = await client.query(`
    SELECT count(*)::int AS n FROM pg_available_extensions WHERE name = 'vector'
  `);
  console.log('pgvector available in catalog:', vectorAvail.rows[0].n > 0 ? 'YES' : 'NO');

  const tables = await client.query(`
    SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename
  `);
  console.log('Existing public tables:', tables.rows.length ? tables.rows.map((r) => r.tablename).join(', ') : '(none)');

  const rls = await client.query(`
    SELECT relname, relrowsecurity FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'public' AND c.relkind = 'r'
  `);
  console.log('RLS enabled on:', rls.rows.filter((r) => r.relrowsecurity).map((r) => r.relname).join(', ') || '(none)');

  const roles = await client.query(`
    SELECT rolname FROM pg_roles WHERE rolname IN ('anon', 'authenticated', 'service_role') ORDER BY rolname
  `);
  console.log('Supabase roles present:', roles.rows.map((r) => r.rolname).join(', ') || '(none)');

  const authUsers = await client.query(`
    SELECT count(*)::int AS n FROM auth.users
  `).catch(() => ({ rows: [{ n: -1 }] }));
  console.log('auth.users rows:', authUsers.rows[0].n);

  const storageBuckets = await client.query(`
    SELECT count(*)::int AS n FROM storage.buckets
  `).catch(() => ({ rows: [{ n: -1 }] }));
  console.log('storage.buckets rows:', storageBuckets.rows[0].n);
} finally {
  await client.end();
}