import { useEffect, useMemo, useState } from 'react';
import { ThemeContext } from './themeStore';

const STORAGE_KEY = 'jansaarthi_theme';

function readPreference() {
  try {
    return localStorage.getItem(STORAGE_KEY) || 'system';
  } catch {
    return 'system';
  }
}

export function ThemeProvider({ children }) {
  const [preference, setPreference] = useState(readPreference);
  const [resolvedTheme, setResolvedTheme] = useState('light');

  useEffect(() => {
    const media = window.matchMedia?.('(prefers-color-scheme: dark)');
    const apply = () => {
      const next = preference === 'system' ? (media?.matches ? 'dark' : 'light') : preference;
      setResolvedTheme(next);
      document.documentElement.dataset.theme = next;
      document.documentElement.style.colorScheme = next;
    };
    apply();
    media?.addEventListener?.('change', apply);
    return () => media?.removeEventListener?.('change', apply);
  }, [preference]);

  const setTheme = (next) => {
    setPreference(next);
    try {
      localStorage.setItem(STORAGE_KEY, next);
    } catch {
      // The visual theme still works for this session when storage is unavailable.
    }
  };

  const value = useMemo(() => ({
    preference,
    resolvedTheme,
    setTheme,
  }), [preference, resolvedTheme]);

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

