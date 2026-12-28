import { createContext, useContext, useEffect, useState } from 'react';
import { authService } from '../services/domainServices';

const AuthContext = createContext(null);

export const AUTH_STATUS = {
  INITIALIZING: 'INITIALIZING',
  UNAUTHENTICATED: 'UNAUTHENTICATED',
  AUTHENTICATED: 'AUTHENTICATED',
  EMAIL_VERIFICATION_REQUIRED: 'EMAIL_VERIFICATION_REQUIRED',
  SESSION_EXPIRED: 'SESSION_EXPIRED',
  ERROR: 'ERROR',
};

function readStoredToken() {
  const raw = localStorage.getItem('jansaarthi_token');
  if (!raw || raw === 'undefined' || raw === 'null') return null;
  return raw;
}

function readStoredUser() {
  try {
    const saved = localStorage.getItem('jansaarthi_user');
    if (!saved || saved === 'undefined' || saved === 'null') return null;
    return JSON.parse(saved);
  } catch {
    return null;
  }
}

function extractSession(res) {
  const accessToken = res?.access_token || res?.token || null;
  const userObj = res?.user || (res?.id && res?.email ? res : null);
  return { accessToken, userObj };
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => readStoredUser());
  const [token, setToken] = useState(() => readStoredToken());
  const [authStatus, setAuthStatus] = useState(() => {
    const t = readStoredToken();
    const u = readStoredUser();
    if (t && u) return AUTH_STATUS.AUTHENTICATED;
    if (t && !u) return AUTH_STATUS.INITIALIZING;
    return AUTH_STATUS.UNAUTHENTICATED;
  });
  const [loading, setLoading] = useState(() => Boolean(readStoredToken() && !readStoredUser()));

  useEffect(() => {
    let active = true;
    if (token && !user) {
      setLoading(true);
      setAuthStatus(AUTH_STATUS.INITIALIZING);
      authService
        .getMe()
        .then((res) => {
          if (!active) return;
          const { userObj } = extractSession(res);
          if (!userObj) throw new Error('Invalid profile response');
          setUser(userObj);
          setAuthStatus(AUTH_STATUS.AUTHENTICATED);
          localStorage.setItem('jansaarthi_user', JSON.stringify(userObj));
        })
        .catch(() => {
          if (!active) return;
          localStorage.removeItem('jansaarthi_token');
          localStorage.removeItem('jansaarthi_user');
          setToken(null);
          setUser(null);
          setAuthStatus(AUTH_STATUS.SESSION_EXPIRED);
        })
        .finally(() => {
          if (active) setLoading(false);
        });
    }
    return () => {
      active = false;
    };
  }, [token, user]);

  useEffect(() => {
    const handleSessionExpired = () => {
      localStorage.removeItem('jansaarthi_token');
      localStorage.removeItem('jansaarthi_user');
      setToken(null);
      setUser(null);
      setAuthStatus(AUTH_STATUS.SESSION_EXPIRED);
      setLoading(false);
    };
    window.addEventListener('jansaarthi:session-expired', handleSessionExpired);
    return () => window.removeEventListener('jansaarthi:session-expired', handleSessionExpired);
  }, []);

  // Keep the backend's privacy-safe active-user heartbeat fresh while an
  // authenticated browser tab is open. This lets shared monitoring count
  // users across devices and backend instances, even when they are idle.
  useEffect(() => {
    if (!token || !user || authStatus !== AUTH_STATUS.AUTHENTICATED) return undefined;

    authService.getMe().catch(() => {});
    const heartbeat = window.setInterval(() => {
      authService.getMe().catch(() => {});
    }, 60_000);

    return () => window.clearInterval(heartbeat);
  }, [token, user, authStatus]);

  const persistSession = (accessToken, userObj) => {
    if (!accessToken || !userObj) {
      throw new Error('Authentication did not return a valid session.');
    }
    setToken(accessToken);
    setUser(userObj);
    setAuthStatus(AUTH_STATUS.AUTHENTICATED);
    localStorage.setItem('jansaarthi_token', accessToken);
    localStorage.setItem('jansaarthi_user', JSON.stringify(userObj));
    return userObj;
  };

  const login = async (credentials) => {
    const res = await authService.login(credentials);
    const { accessToken, userObj } = extractSession(res);
    return persistSession(accessToken, userObj);
  };

  const register = async (payload) => {
    const normalized = {
      email: payload.email,
      password: payload.password,
      full_name: payload.full_name || payload.fullName,
      phone: payload.phone,
      state: payload.state,
      preferred_language: payload.preferred_language || payload.preferredLanguage,
    };
    const res = await authService.register(normalized);
    const { accessToken, userObj } = extractSession(res);
    return persistSession(accessToken, userObj);
  };

  const completeOtpAuth = (authToken, authUser) => persistSession(authToken, authUser);

  const adminLogin = async (credentials) => {
    const res = await authService.adminLogin(credentials);
    const { accessToken, userObj } = extractSession(res);
    return persistSession(accessToken, userObj);
  };

  const updateUserProfile = async (payload) => {
    const res = await authService.updateProfile(payload);
    const { userObj } = extractSession(res);
    if (userObj) {
      setUser(userObj);
      localStorage.setItem('jansaarthi_user', JSON.stringify(userObj));
    }
    return userObj;
  };

  const logout = () => {
    setToken(null);
    setUser(null);
    setAuthStatus(AUTH_STATUS.UNAUTHENTICATED);
    localStorage.removeItem('jansaarthi_token');
    localStorage.removeItem('jansaarthi_user');
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        authStatus,
        isAuthenticated: Boolean(token && user && authStatus === AUTH_STATUS.AUTHENTICATED),
        loading,
        login,
        register,
        completeOtpAuth,
        adminLogin,
        updateUserProfile,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return ctx;
}
