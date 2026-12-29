import test from 'node:test';
import assert from 'node:assert/strict';
import { getReleaseHash, getReleaseTag } from '../scripts/release-hash.mjs';

test('release hash is stable for an unchanged snapshot', () => {
  const snapshot = { meta: { release: 'v1' }, fields: ['name'], rows: [['Scheme A']] };
  assert.equal(getReleaseTag(snapshot), 'v1');
  assert.equal(getReleaseHash(snapshot), getReleaseHash(structuredClone(snapshot)));
});

test('release hash changes when an existing row changes without changing row count', () => {
  const before = { meta: { release: 'v1' }, fields: ['name', 'benefit'], rows: [['Scheme A', '₹500']] };
  const after = { meta: { release: 'v1' }, fields: ['name', 'benefit'], rows: [['Scheme A', '₹700']] };
  assert.equal(before.rows.length, after.rows.length);
  assert.notEqual(getReleaseHash(before), getReleaseHash(after));
});
