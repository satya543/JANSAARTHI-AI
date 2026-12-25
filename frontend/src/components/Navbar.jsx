import { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import { Menu, X, LogOut, UserCircle2, ArrowUpRight, Sparkles } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import LanguageSelector from './LanguageSelector';

export default function Navbar({ onToggleSidebar, showSidebarToggle = false }) {
  const { isAuthenticated, user, logout } = useAuth();
  const { t } = useLanguage();
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleLogout = () => {
    logout();
    setMobileMenuOpen(false);
    navigate('/');
  };

  const publicLinks = [
    { to: '/', label: t.publicNav.home },
    { to: '/schemes', label: t.publicNav.schemes },
    { to: '/how-it-works', label: t.publicNav.howItWorks },
    { to: '/ai-assistant', label: t.publicNav.assistant },
    { to: '/about', label: t.publicNav.about },
    { to: '/resources', label: t.publicNav.resources },
    { to: '/contact', label: t.publicNav.contact },
  ];

  return (
    <header className="sticky top-0 z-40 border-b border-white/10 bg-[#070B0E]/85 backdrop-blur-xl">
      <div className="mx-auto flex h-18 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3">
          {showSidebarToggle && (
            <button
              type="button"
              onClick={onToggleSidebar}
              className="inline-flex items-center justify-center rounded-xl border border-white/15 bg-[#121B20] p-2 text-[#F1F5F9] hover:border-[#10B981]/50 lg:hidden"
              aria-label="Toggle workspace sidebar"
            >
              <Menu className="h-4 w-4" />
            </button>
          )}

          <Link to="/" className="group flex items-center gap-3">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#10B981] to-[#059669] text-xs font-bold tracking-wider text-[#070B0E] shadow-[0_0_20px_rgba(16,185,129,0.35)] transition-transform duration-300 group-hover:scale-105">
              JS
            </span>
            <div className="leading-none">
              <span className="font-display block text-lg font-bold tracking-tight text-[#F1F5F9]">
                {t.brand}
              </span>
              <span className="hidden sm:block text-[10px] font-semibold uppercase tracking-[0.18em] text-[#10B981]">
                {t.tagline}
              </span>
            </div>
          </Link>
        </div>

        {/* 7 Public Navigation Destinations */}
        <nav className="hidden xl:flex items-center gap-5" aria-label="Primary navigation">
          {publicLinks.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              className={({ isActive }) =>
                `relative py-1.5 text-[13px] font-medium tracking-wide transition-colors ${
                  isActive ? 'text-[#10B981] font-semibold' : 'text-[#94A3B8] hover:text-[#F1F5F9]'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <span>{item.label}</span>
                  {isActive && (
                    <span className="absolute bottom-0 left-0 right-0 h-[2px] rounded-full bg-[#10B981] shadow-[0_0_8px_#10B981]" />
                  )}
                </>
              )}
            </NavLink>
          ))}
        </nav>

        <div className="flex items-center gap-2.5">
          <LanguageSelector compact />

          {isAuthenticated ? (
            <div className="flex items-center gap-2">
              <Link
                to="/dashboard"
                className="hidden sm:inline-flex items-center gap-2 rounded-full border border-[#10B981]/35 bg-[#121B20] px-3.5 py-1.5 text-xs font-semibold text-[#F1F5F9] hover:border-[#10B981] transition-colors"
              >
                <UserCircle2 className="h-4 w-4 text-[#10B981]" />
                <span>{user?.fullName?.split(' ')[0] || t.nav.dashboard}</span>
              </Link>
              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex items-center gap-1 rounded-full border border-white/15 bg-[#121B20] px-3 py-1.5 text-xs font-medium text-[#94A3B8] hover:border-white/30 hover:text-[#F1F5F9] transition-colors"
                aria-label={t.nav.logout}
              >
                <LogOut className="h-3.5 w-3.5" />
                <span className="hidden md:inline">{t.nav.logout}</span>
              </button>
            </div>
          ) : (
            <div className="hidden sm:flex items-center gap-2">
              <Link
                to="/login"
                className="rounded-full px-4 py-1.5 text-xs font-semibold text-[#94A3B8] hover:text-[#F1F5F9] transition-colors"
              >
                {t.nav.login}
              </Link>
              <Link
                to="/register"
                className="inline-flex items-center gap-1.5 rounded-full bg-[#10B981] px-4 py-2 text-xs font-bold text-[#070B0E] hover:bg-[#34D399] transition-colors shadow-[0_0_20px_rgba(16,185,129,0.25)]"
              >
                <span>{t.nav.register}</span>
                <ArrowUpRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          )}

          <button
            type="button"
            onClick={() => setMobileMenuOpen((v) => !v)}
            className="inline-flex items-center justify-center rounded-xl border border-white/15 bg-[#121B20] p-2 text-[#F1F5F9] hover:border-[#10B981]/50 xl:hidden"
            aria-label="Toggle navigation menu"
            aria-expanded={mobileMenuOpen}
          >
            {mobileMenuOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
          </button>
        </div>
      </div>

      {mobileMenuOpen && (
        <div className="border-t border-white/10 bg-[#0D1418] px-4 py-5 xl:hidden">
          <nav className="grid gap-1.5" aria-label="Mobile navigation">
            {publicLinks.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                onClick={() => setMobileMenuOpen(false)}
                className={({ isActive }) =>
                  `flex items-center justify-between rounded-xl px-3.5 py-2.5 text-sm font-medium ${
                    isActive
                      ? 'bg-[#10B981]/15 text-[#10B981] border border-[#10B981]/30'
                      : 'text-[#94A3B8] hover:bg-[#121B20] hover:text-[#F1F5F9]'
                  }`
                }
              >
                <span>{item.label}</span>
                <ArrowUpRight className="h-3.5 w-3.5 opacity-60" />
              </NavLink>
            ))}
          </nav>

          {!isAuthenticated ? (
            <div className="mt-4 grid grid-cols-2 gap-2.5 border-t border-white/10 pt-4">
              <Link
                to="/login"
                onClick={() => setMobileMenuOpen(false)}
                className="rounded-full border border-white/15 py-2.5 text-center text-xs font-semibold text-[#F1F5F9]"
              >
                {t.nav.login}
              </Link>
              <Link
                to="/register"
                onClick={() => setMobileMenuOpen(false)}
                className="rounded-full bg-[#10B981] py-2.5 text-center text-xs font-bold text-[#070B0E]"
              >
                {t.nav.register}
              </Link>
            </div>
          ) : (
            <div className="mt-4 border-t border-white/10 pt-4">
              <Link
                to="/dashboard"
                onClick={() => setMobileMenuOpen(false)}
                className="flex items-center justify-center gap-2 rounded-full bg-[#10B981] py-2.5 text-xs font-bold text-[#070B0E]"
              >
                <Sparkles className="h-3.5 w-3.5" /> {t.nav.workspace}
              </Link>
            </div>
          )}
        </div>
      )}
    </header>
  );
}
