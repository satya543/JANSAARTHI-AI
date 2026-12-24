/**
 * Lightweight frontend performance & error telemetry.
 * Never holds Grafana credentials or tokens in browser code;
 * forwards sanitized events only when VITE_TELEMETRY_ENDPOINT is configured.
 */

const TELEMETRY_ENDPOINT = import.meta.env.VITE_TELEMETRY_ENDPOINT || '';

export function reportWebVital(metric) {
  if (!TELEMETRY_ENDPOINT) return;
  try {
    const payload = JSON.stringify({
      type: 'web_vital',
      name: metric.name,
      value: Math.round(metric.value),
      path: window.location.pathname,
      ts: Date.now(),
    });
    navigator.sendBeacon?.(TELEMETRY_ENDPOINT, payload);
  } catch {
    // Ignore telemetry errors
  }
}

export function reportApiFailure({ url, status, message }) {
  if (!TELEMETRY_ENDPOINT) return;
  try {
    const payload = JSON.stringify({
      type: 'api_error',
      url,
      status,
      message: String(message || '').slice(0, 160),
      ts: Date.now(),
    });
    navigator.sendBeacon?.(TELEMETRY_ENDPOINT, payload);
  } catch {
    // Ignore telemetry errors
  }
}
