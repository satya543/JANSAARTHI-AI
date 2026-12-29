import crypto from 'node:crypto';

export function getReleaseTag(data) {
  return data.meta?.release || data.meta?.snapshot || 'schemes-register';
}

export function getReleaseHash(data) {
  return crypto.createHash('sha256')
    .update(JSON.stringify({
      releaseTag: getReleaseTag(data),
      fields: data.fields || [],
      rows: data.rows || [],
    }))
    .digest('hex');
}
