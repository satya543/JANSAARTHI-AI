import { useEffect, useMemo } from 'react';
import { ThemeContext } from './themeStore';

export function ThemeProvider({ children }) {
  useEffect(() => {
    document.documentElement.dataset.theme = 'light';
    document.documentElement.style.colorScheme = 'light';
    try {
      localStorage.removeItem('jansaarthi_theme');
    } catch {
      // The fixed palette still applies when storage is unavailable.
    }
  }, []);

  const value = useMemo(() => ({
    preference: 'light',
    resolvedTheme: 'light',
    setTheme: () => {},
  }), []);

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

