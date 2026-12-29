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
    <header className="sticky top-0 z-40 border-b border-[#D9D1C3] bg-[#F8F5EE]/95 text-[#17243A] shadow-[0_10px_35px_-28px_rgba(25,39,60,.3)] backdrop-blur-xl">
      <div className="mx-auto flex h-18 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3">
          {showSidebarToggle && (
            <button
              type="button"
              onClick={onToggleSidebar}
              className="inline-flex items-center justify-center rounded-xl border border-[#D9D1C3] bg-white p-2 text-[#17243A] hover:bg-[#E9EDF5] lg:hidden"
              aria-label="Toggle workspace sidebar"
            >
              <Menu className="h-4 w-4" />
            </button>
          )}

          <Link to="/" className="group flex items-center gap-3">
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#203A66] text-xs font-bold tracking-wider text-white shadow-sm transition-transform duration-300 group-hover:scale-105">
              JS
            </span>
            <div className="leading-none">
                <span className="font-display block text-xl font-bold tracking-tight text-[#17243A]">
                {t.brand}
              </span>
                <span className="hidden sm:block text-[10px] font-semibold uppercase tracking-[0.14em] text-[#66758D]">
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
                    ? 'text-[#203A66] font-semibold'
                    : 'text-[#5C6879] hover:text-[#203A66]'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <span>{item.label}</span>
                  {isActive && (
                    <span className="absolute bottom-0 left-0 right-0 h-[2px] rounded-full bg-[#D17842]" />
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
            className="inline-flex h-9 w-9 items-center justify-center rounded-full border border-[#D9D1C3] bg-white text-[#203A66] transition hover:bg-[#E9EDF5]"
          >
            {resolvedTheme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>

          {isAuthenticated ? (
            <div className="flex items-center gap-2">
              <Link
                to="/dashboard"
                className="hidden sm:inline-flex items-center gap-2 rounded-full border border-[#D9D1C3] bg-white px-3.5 py-1.5 text-xs font-semibold text-[#203A66] hover:bg-[#E9EDF5] transition-colors"
              >
                <UserCircle2 className="h-4 w-4 text-[#D17842]" />
                <span>{firstName || t.nav.dashboard}</span>
              </Link>
              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex items-center gap-1 rounded-full border border-[#D9D1C3] bg-white px-3 py-1.5 text-xs font-medium text-[#5C6879] hover:border-[#203A66] hover:text-[#203A66] transition-colors"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">{t.nav.logout}</span>
              </button>
            </div>
          ) : (
            <div className="hidden sm:flex items-center gap-2">
              <Link
                to="/login"
                className="rounded-full border border-[#D9D1C3] bg-white px-4 py-1.5 text-xs font-semibold text-[#203A66] hover:bg-[#E9EDF5] transition-colors"
              >
                {t.nav.login}
              </Link>
              <Link
                to="/register"
                className="inline-flex items-center gap-1.5 rounded-full bg-[#203A66] px-4 py-1.5 text-xs font-semibold text-white hover:bg-[#2E5286] transition-colors shadow-sm"
              >
                <span>{t.nav.register}</span>
                <ArrowRight className="h-3.5 w-3.5 text-[#F0BB7B]" />
              </Link>
            </div>
          )}

          <button
            type="button"
            onClick={() => setMobileMenuOpen((v) => !v)}
              className="inline-flex items-center justify-center rounded-xl border border-[#D9D1C3] bg-white p-2 text-[#17243A] md:hidden"
            aria-label="Toggle mobile menu"
            aria-expanded={mobileMenuOpen}
          >
            {mobileMenuOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
          </button>
        </div>
      </div>

      {mobileMenuOpen && (
        <div className="border-t border-[#D9D1C3] bg-[#F8F5EE] px-4 py-4 text-[#17243A] md:hidden">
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
                      ? 'bg-[#DCE7F7] text-[#17243A]'
                      : 'text-[#5C6879] hover:bg-white'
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
                className="flex-1 rounded-full border border-[#D9D1C3] py-2 text-center text-xs font-semibold text-[#203A66]"
              >
                {t.nav.login}
              </Link>
              <Link
                to="/register"
                onClick={() => setMobileMenuOpen(false)}
                className="flex-1 rounded-full bg-[#203A66] py-2 text-center text-xs font-semibold text-white"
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
