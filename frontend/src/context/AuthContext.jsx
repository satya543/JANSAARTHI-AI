import { createContext, useContext, useEffect, useState } from 'react';
import { authService } from '../services/domainServices';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const saved = localStorage.getItem('jansaarthi_user');
    return saved ? JSON.parse(saved) : null;
  });
  const [token, setToken] = useState(() => localStorage.getItem('jansaarthi_token'));
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (token && !user) {
      setLoading(true);
      authService
        .getMe()
        .then((res) => {
          setUser(res.user);
          localStorage.setItem('jansaarthi_user', JSON.stringify(res.user));
        })
        .catch(() => {
          localStorage.removeItem('jansaarthi_token');
          localStorage.removeItem('jansaarthi_user');
          setToken(null);
        })
        .finally(() => setLoading(false));
    }
  }, [token, user]);

  const login = async (credentials) => {
    const res = await authService.login(credentials);
    setToken(res.token);
    setUser(res.user);
    localStorage.setItem('jansaarthi_token', res.token);
    localStorage.setItem('jansaarthi_user', JSON.stringify(res.user));
    return res.user;
  };

  const register = async (payload) => {
    const res = await authService.register(payload);
    setToken(res.token);
    setUser(res.user);
    localStorage.setItem('jansaarthi_token', res.token);
    localStorage.setItem('jansaarthi_user', JSON.stringify(res.user));
    return res.user;
  };

  const updateUserProfile = async (payload) => {
    const res = await authService.updateProfile(payload);
    setUser(res.user);
    localStorage.setItem('jansaarthi_user', JSON.stringify(res.user));
    return res.user;
  };

  const logout = () => {
    setToken(null);
    setUser(null);
    localStorage.removeItem('jansaarthi_token');
    localStorage.removeItem('jansaarthi_user');
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: Boolean(token && user),
        loading,
        login,
        register,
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
