import './env.mjs';
import { requireVars } from './env.mjs';

requireVars(['GEMINI_EMBED_API_KEY']);

const API_KEY = process.env.GEMINI_EMBED_API_KEY;
const MODEL = 'gemini-embedding-001';
const URL = `https://generativelanguage.googleapis.com/v1beta/models/${MODEL}:embedContent`;

const body = {
  content: { parts: [{ text: 'Pradhan Mantri Kisan Samman Nidhi (PM-KISAN): income support of 6000 rupees per year to landholding farmer families in India.' }] },
  outputDimensionality: 768,
};

const res = await fetch(URL, {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'x-goog-api-key': API_KEY,
  },
  body: JSON.stringify(body),
});

const text = await res.text();
if (!res.ok) {
  console.log('HTTP', res.status);
  console.log(text.slice(0, 800));
  process.exit(1);
}

const json = JSON.parse(text);
const values = json.embedding?.values ?? [];
console.log('HTTP', res.status);
console.log('embedding model:', json.embedding?.model ?? MODEL);
console.log('dimensionality:', values.length);
console.log('first 5 dims:', values.slice(0, 5).map((v) => v.toFixed(6)).join(', '));
const norm = Math.sqrt(values.reduce((s, v) => s + v * v, 0));
console.log('L2 norm:', norm.toFixed(6));