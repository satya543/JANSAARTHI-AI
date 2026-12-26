import { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import { Menu, X, LogOut, UserCircle2, ArrowRight } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import LanguageSelector from './LanguageSelector';

export default function Navbar({ onToggleSidebar, showSidebarToggle = false }) {
  const { isAuthenticated, user, logout } = useAuth();
  const { t, language } = useLanguage();
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleLogout = () => {
    logout();
    setMobileMenuOpen(false);
    navigate('/');
  };

  // V3 Public Navigation: Strictly 4 minimal destinations
  const publicLinks = [
    { to: '/', label: t.publicNav.home || 'Home' },
    { to: '/about', label: t.publicNav.about || 'About Us' },
    { to: '/how-it-works', label: t.publicNav.howItWorks || 'How It Works' },
    { to: '/contact', label: language === 'en' ? 'Contact Details' : (t.publicNav.contact || 'Contact Details') },
  ];

  return (
    <header className="sticky top-0 z-40 border-b border-[#173A32]/12 bg-[#F7F5ED]/92 backdrop-blur-md">
      <div className="mx-auto flex h-18 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3">
          {showSidebarToggle && (
            <button
              type="button"
              onClick={onToggleSidebar}
              className="inline-flex items-center justify-center rounded-xl border border-[#173A32]/20 bg-white p-2 text-[#173A32] hover:bg-[#DCE8D8]/40 lg:hidden"
              aria-label="Toggle workspace sidebar"
            >
              <Menu className="h-4 w-4" />
            </button>
          )}

          <Link to="/" className="group flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#173A32] text-xs font-bold tracking-wider text-[#F7F5ED] shadow-sm transition-transform duration-300 group-hover:scale-105">
              JS
            </span>
            <div className="leading-none">
              <span className="font-display block text-xl font-bold tracking-tight text-[#173A32]">
                {t.brand}
              </span>
              <span className="hidden sm:block text-[10px] font-semibold uppercase tracking-[0.18em] text-[#245B4A]">
                {t.tagline}
              </span>
            </div>
          </Link>
        </div>

        {/* Minimal 4-item Public Navigation */}
        <nav className="hidden md:flex items-center gap-7" aria-label="Primary navigation">
          {publicLinks.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              className={({ isActive }) =>
                `relative py-1.5 text-sm font-medium transition-colors ${
                  isActive
                    ? 'text-[#173A32] font-semibold'
                    : 'text-[#52605B] hover:text-[#173A32]'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <span>{item.label}</span>
                  {isActive && (
                    <span className="absolute bottom-0 left-0 right-0 h-[2px] rounded-full bg-[#C7A96B]" />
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
                className="hidden sm:inline-flex items-center gap-2 rounded-full border border-[#173A32]/25 bg-white px-3.5 py-1.5 text-xs font-semibold text-[#173A32] hover:bg-[#DCE8D8]/40 transition-colors"
              >
                <UserCircle2 className="h-4 w-4 text-[#245B4A]" />
                <span>{user?.fullName?.split(' ')[0] || t.nav.dashboard}</span>
              </Link>
              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex items-center gap-1 rounded-full border border-[#173A32]/15 bg-white px-3 py-1.5 text-xs font-medium text-[#52605B] hover:border-[#173A32]/40 hover:text-[#173A32] transition-colors"
                aria-label={t.nav.logout}
              >
                <LogOut className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">{t.nav.logout}</span>
              </button>
            </div>
          ) : (
            <div className="hidden sm:flex items-center gap-2">
              <Link
                to="/login"
                className="rounded-full px-4 py-1.5 text-xs font-semibold text-[#173A32] hover:bg-[#DCE8D8]/50 transition-colors"
              >
                {t.nav.login}
              </Link>
              <Link
                to="/register"
                className="inline-flex items-center gap-1.5 rounded-full bg-[#173A32] px-4 py-2 text-xs font-semibold text-[#F7F5ED] shadow-sm hover:bg-[#245B4A] transition-colors"
              >
                <span>{t.nav.register}</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          )}

          <button
            type="button"
            onClick={() => setMobileMenuOpen((prev) => !prev)}
            className="inline-flex items-center justify-center rounded-xl border border-[#173A32]/20 bg-white p-2 text-[#173A32] md:hidden"
            aria-label="Toggle navigation menu"
            aria-expanded={mobileMenuOpen}
          >
            {mobileMenuOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
          </button>
        </div>
      </div>

      {mobileMenuOpen && (
        <div className="border-t border-[#173A32]/10 bg-[#F7F5ED] px-4 py-4 md:hidden">
          <nav className="flex flex-col gap-1" aria-label="Mobile navigation">
            {publicLinks.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                onClick={() => setMobileMenuOpen(false)}
                className={({ isActive }) =>
                  `rounded-xl px-3 py-2 text-sm font-medium ${
                    isActive
                      ? 'bg-[#DCE8D8]/70 text-[#173A32] font-semibold'
                      : 'text-[#52605B] hover:bg-[#EAE8DF]'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
            {!isAuthenticated && (
              <div className="mt-3 flex gap-2 border-t border-[#173A32]/10 pt-3">
                <Link
                  to="/login"
                  onClick={() => setMobileMenuOpen(false)}
                  className="flex-1 rounded-full border border-[#173A32]/25 py-2 text-center text-xs font-semibold text-[#173A32]"
                >
                  {t.nav.login}
                </Link>
                <Link
                  to="/register"
                  onClick={() => setMobileMenuOpen(false)}
                  className="flex-1 rounded-full bg-[#173A32] py-2 text-center text-xs font-semibold text-[#F7F5ED]"
                >
                  {t.nav.register}
                </Link>
              </div>
            )}
          </nav>
        </div>
      )}
    </header>
  );
}
