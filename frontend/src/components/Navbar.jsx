import { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import { Menu, X, LogOut, UserCircle2, ArrowRight, Moon, Sun } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import LanguageSelector from './LanguageSelector';
import { useTheme } from '../context/useTheme';

export default function Navbar({ onToggleSidebar, showSidebarToggle = false }) {
  const { isAuthenticated, user, logout } = useAuth();
  const { t, language } = useLanguage();
  const { resolvedTheme, setTheme } = useTheme();
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleLogout = () => {
    logout();
    setMobileMenuOpen(false);
    navigate('/');
  };

  const publicLinks = [
    { to: '/', label: t.publicNav.home || 'Home' },
    { to: '/about', label: t.publicNav.about || 'About Us' },
    { to: '/how-it-works', label: t.publicNav.howItWorks || 'How It Works' },
    { to: '/contact', label: language === 'en' ? 'Contact Details' : (t.publicNav.contact || 'Contact Details') },
  ];

  const firstName = (user?.full_name || user?.fullName || '').split(' ')[0];

  return (
    <header className="sticky top-0 z-40 border-b border-white/10 bg-[#0A363B]/95 text-white shadow-[0_10px_35px_-24px_rgba(0,0,0,.7)] backdrop-blur-xl">
      <div className="mx-auto flex h-18 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3">
          {showSidebarToggle && (
            <button
              type="button"
              onClick={onToggleSidebar}
              className="inline-flex items-center justify-center rounded-xl border border-white/15 bg-white/10 p-2 text-white hover:bg-white/20 lg:hidden"
              aria-label="Toggle workspace sidebar"
            >
              <Menu className="h-4 w-4" />
            </button>
          )}

          <Link to="/" className="group flex items-center gap-3">
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-[#14635F] via-[#177F76] to-[#C49A5C] text-xs font-bold tracking-wider text-white shadow-sm transition-transform duration-300 group-hover:scale-105">
              JS
            </span>
            <div className="leading-none">
                <span className="font-display block text-xl font-bold tracking-tight text-white">
                {t.brand}
              </span>
              <span className="hidden sm:block text-[10px] font-semibold uppercase tracking-[0.18em] text-emerald-200">
                {t.tagline}
              </span>
            </div>
          </Link>
        </div>

        <nav className="hidden md:flex items-center gap-7" aria-label="Primary navigation">
          {publicLinks.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              className={({ isActive }) =>
                `relative py-1.5 text-sm font-medium transition-colors ${
                  isActive
                    ? 'text-white font-semibold'
                    : 'text-emerald-50/70 hover:text-white'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <span>{item.label}</span>
                  {isActive && (
                    <span className="absolute bottom-0 left-0 right-0 h-[2px] rounded-full bg-emerald-300" />
                  )}
                </>
              )}
            </NavLink>
          ))}
        </nav>

        <div className="flex items-center gap-2.5">
          <LanguageSelector compact />

          <button
            type="button"
            onClick={() => setTheme(resolvedTheme === 'dark' ? 'light' : 'dark')}
            aria-label={resolvedTheme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
            title={resolvedTheme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
            className="inline-flex h-9 w-9 items-center justify-center rounded-full border border-white/15 bg-white/10 text-emerald-100 transition hover:bg-white/20 hover:text-white"
          >
            {resolvedTheme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>

          {isAuthenticated ? (
            <div className="flex items-center gap-2">
              <Link
                to="/dashboard"
                className="hidden sm:inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-white/20 transition-colors"
              >
                <UserCircle2 className="h-4 w-4 text-emerald-200" />
                <span>{firstName || t.nav.dashboard}</span>
              </Link>
              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex items-center gap-1 rounded-full border border-white/15 bg-white/10 px-3 py-1.5 text-xs font-medium text-emerald-50 hover:border-white/35 hover:text-white transition-colors"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">{t.nav.logout}</span>
              </button>
            </div>
          ) : (
            <div className="hidden sm:flex items-center gap-2">
              <Link
                to="/login"
                className="rounded-full border border-[#10243A]/20 bg-white px-4 py-1.5 text-xs font-semibold text-[#10243A] hover:bg-[#E8F1FA] transition-colors"
              >
                {t.nav.login}
              </Link>
              <Link
                to="/register"
                className="inline-flex items-center gap-1.5 rounded-full bg-[#10243A] px-4 py-1.5 text-xs font-semibold text-white hover:bg-[#245B9B] transition-colors shadow-sm"
              >
                <span>{t.nav.register}</span>
                <ArrowRight className="h-3.5 w-3.5 text-[#A9DCC7]" />
              </Link>
            </div>
          )}

          <button
            type="button"
            onClick={() => setMobileMenuOpen((v) => !v)}
              className="inline-flex items-center justify-center rounded-xl border border-white/15 bg-white/10 p-2 text-white md:hidden"
            aria-label="Toggle mobile menu"
            aria-expanded={mobileMenuOpen}
          >
            {mobileMenuOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
          </button>
        </div>
      </div>

      {mobileMenuOpen && (
        <div className="border-t border-white/10 bg-[#0A363B] px-4 py-4 text-white md:hidden">
          <div className="flex flex-col gap-1">
            {publicLinks.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                onClick={() => setMobileMenuOpen(false)}
                className={({ isActive }) =>
                  `rounded-xl px-3.5 py-2.5 text-sm font-medium ${
                    isActive
                      ? 'bg-emerald-100 text-[#0A363B]'
                      : 'text-emerald-50/80 hover:bg-white/10'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </div>

          {!isAuthenticated && (
            <div className="mt-4 flex gap-2 border-t border-white/10 pt-3">
              <Link
                to="/login"
                onClick={() => setMobileMenuOpen(false)}
                className="flex-1 rounded-full border border-white/20 py-2 text-center text-xs font-semibold text-white"
              >
                {t.nav.login}
              </Link>
              <Link
                to="/register"
                onClick={() => setMobileMenuOpen(false)}
                className="flex-1 rounded-full bg-emerald-100 py-2 text-center text-xs font-semibold text-[#0A363B]"
              >
                {t.nav.register}
              </Link>
            </div>
          )}
        </div>
      )}
    </header>
  );
}
