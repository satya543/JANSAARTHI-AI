import { config as dotenvConfig } from 'dotenv';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, '..', '..');

dotenvConfig({ path: path.join(repoRoot, 'backend', '.env') });
dotenvConfig({ path: path.join(repoRoot, '.env') });
dotenvConfig({ path: path.join(repoRoot, 'frontend', '.env') });

export const REQUIRED_BACKEND_VARS = [
  'SUPABASE_URL',
  'SUPABASE_SECRET_KEY',
  'DATABASE_URL',
  'GEMINI_EMBED_API_KEY',
];

export function requireVars(names) {
  const missing = names.filter((n) => !process.env[n]);
  if (missing.length) {
    console.error(`Missing required environment variables: ${missing.join(', ')}`);
    console.error(`Set them in ${path.join(repoRoot, 'backend', '.env')} (never committed).`);
    process.exit(1);
  }
}

export { repoRoot };