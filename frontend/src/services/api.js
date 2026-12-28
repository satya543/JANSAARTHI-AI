import axios from 'axios';
import { reportApiFailure } from './telemetry';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';
export const USE_MOCK_API = import.meta.env.VITE_USE_MOCK_API === 'true';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
});

const PUBLIC_AUTH_PATHS = ['/auth/login', '/auth/register', '/auth/otp/', '/auth/forgot-password', '/auth/reset-password', '/admin/auth/login'];

function isPublicAuthPath(url = '') {
  return PUBLIC_AUTH_PATHS.some((p) => url.startsWith(p));
}

function classifyApiError(error) {
  const status = error.response?.status;
  const data = error.response?.data || {};
  const detail = typeof data.detail === 'string'
    ? data.detail
    : Array.isArray(data.detail)
      ? data.detail.map((d) => d.msg || '').filter(Boolean).join('. ')
      : null;
  const code = data.error_code;

  if (!status && (error.code === 'ECONNABORTED' || error.code === 'ETIMEDOUT')) {
    return 'The server took too long to respond. Please try again shortly.';
  }

  if (status === 401) {
    if (code === 'invalid_credentials') return 'Invalid email or password.';
    if (code === 'otp_expired') return 'Your verification code has expired. Please request a new one.';
    if (code === 'invalid_otp') return 'Invalid verification code. Please check all 6 digits.';
    if (code === 'otp_max_attempts') return 'Maximum verification attempts exceeded. Please request a new code.';
    if (code === 'token_expired') return 'Your session has expired. Please sign in again.';
    if (code === 'email_not_verified') return 'This account has not been confirmed by Supabase. Contact support for help signing in.';
    return detail || 'Authentication required. Please sign in again.';
  }
  if (status === 403) return detail || 'Access denied. You do not have permission for this action.';
  if (status === 429) return detail || 'Too many attempts. Please wait a moment and try again.';
  if (status === 503) {
    if (code === 'email_provider_not_configured') return detail || 'Email verification is not configured on the backend.';
    if (code === 'email_delivery_unavailable') return detail || 'Email verification is temporarily unavailable. Please try again shortly.';
    if (code === 'database_unavailable') return detail || 'Database service is temporarily unavailable. Please try again shortly.';
    if (code === 'ai_service_unavailable' || code === 'ai_service_timeout') {
      return detail || 'AI assistant service is temporarily unavailable. Please try again shortly.';
    }
    if (code === 'auth_not_configured') return 'Authentication service is not configured on the backend.';
    return detail || 'A backend service is temporarily unavailable. Please try again shortly.';
  }
  if (status === 500) return detail || 'An internal server error occurred. Please try again.';
  return detail || data.error?.message || data.message || error.message || 'An unexpected network error occurred.';
}

apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('jansaarthi_token');
    const url = config.url || '';
    if (token && token !== 'undefined' && token !== 'null' && !isPublicAuthPath(url)) {
      config.headers.Authorization = `Bearer ${token}`;
    } else if (config.headers?.Authorization && isPublicAuthPath(url)) {
      delete config.headers.Authorization;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

apiClient.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const status = error.response?.status;
    const url = error.config?.url || '';
    if (status === 401 && !isPublicAuthPath(url)) {
      localStorage.removeItem('jansaarthi_token');
      localStorage.removeItem('jansaarthi_user');
      if (typeof window !== 'undefined') {
        window.dispatchEvent(new CustomEvent('jansaarthi:session-expired'));
      }
    }
    const message = classifyApiError(error);
    reportApiFailure({
      url: url || 'unknown',
      status: status || 0,
      message,
    });
    const enriched = new Error(message);
    enriched.status = status;
    enriched.errorCode = error.response?.data?.error_code;
    return Promise.reject(enriched);
  }
);
