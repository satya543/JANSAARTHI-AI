import pg from 'pg';
import './env.mjs';

const ref = 'dmnvahgyinxkbvhtkckz';
const password = new URL(process.env.DATABASE_URL).password;

const regions = [
  'ap-south-1', 'ap-southeast-1', 'ap-southeast-2', 'ap-northeast-1', 'ap-northeast-2',
  'us-east-1', 'us-east-2', 'us-west-1', 'us-west-2',
  'eu-west-1', 'eu-west-2', 'eu-west-3', 'eu-central-1', 'eu-central-2', 'eu-north-1',
  'sa-east-1', 'ca-central-1', 'me-south-1', 'me-central-1', 'af-south-1', 'il-central-1',
  'ap-southeast-3', 'ap-southeast-4', 'ap-south-2', 'eu-south-1', 'eu-south-2',
];

for (const region of regions) {
  const url = `postgresql://postgres.${ref}:${encodeURIComponent(password)}@aws-0-${region}.pooler.supabase.com:5432/postgres`;
  const client = new pg.Client({ connectionString: url, ssl: { rejectUnauthorized: false }, connectionTimeoutMillis: 6000 });
  try {
    await client.connect();
    const v = await client.query('select 1 as ok');
    console.log(`SUCCESS region=${region}`);
    await client.end();
    break;
  } catch (e) {
    const msg = (e.message || '').slice(0, 90);
    console.log(`fail ${region}: ${msg}`);
    try { await client.end(); } catch { /* ignore */ }
  }
}