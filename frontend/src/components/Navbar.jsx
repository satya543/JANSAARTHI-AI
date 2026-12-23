import { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import { Menu, X, LogOut, UserCircle2, ArrowUpRight } from 'lucide-react';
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
    { to: '/assistant', label: t.publicNav.assistant },
    { to: '/about', label: t.publicNav.about },
    { to: '/resources', label: t.publicNav.resources },
    { to: '/contact', label: t.publicNav.contact },
  ];

  return (
    <header className="sticky top-0 z-40 border-b border-[#B7C5A5]/70 bg-[#F5F2E8]/92 backdrop-blur-md">
      <div className="mx-auto flex h-18 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3">
          {showSidebarToggle && (
            <button
              type="button"
              onClick={onToggleSidebar}
              className="inline-flex items-center justify-center rounded-full border border-[#B7C5A5] p-2 text-[#293F30] hover:bg-[#DCE3C8] lg:hidden"
              aria-label="Toggle workspace sidebar"
            >
              <Menu className="h-4 w-4" />
            </button>
          )}

          <Link to="/" className="group flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-full bg-[#405B43] text-xs font-bold tracking-wider text-[#F5F2E8] transition-transform duration-300 group-hover:scale-105">
              JS
            </span>
            <div className="leading-none">
              <span className="font-heading block text-xl font-bold tracking-tight text-[#293F30]">
                {t.brand}
              </span>
              <span className="hidden sm:block text-[10px] font-medium uppercase tracking-[0.16em] text-[#405B43]">
                Citizen Service Platform
              </span>
            </div>
          </Link>
        </div>

        {/* 7 Public Navigation Destinations */}
        <nav className="hidden xl:flex items-center gap-6" aria-label="Primary navigation">
          {publicLinks.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              className={({ isActive }) =>
                `relative py-1 text-[13px] font-medium tracking-wide transition-colors ${
                  isActive ? 'text-[#293F30] font-semibold' : 'text-[#30352F]/80 hover:text-[#293F30]'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <span>{item.label}</span>
                  {isActive && (
                    <span className="absolute bottom-0 left-0 right-0 h-[1.5px] bg-[#405B43]" />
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
                className="hidden sm:inline-flex items-center gap-2 rounded-full border border-[#B7C5A5] bg-[#E8EDDC] px-3.5 py-1.5 text-xs font-semibold text-[#293F30] hover:bg-[#DCE3C8] transition-colors"
              >
                <UserCircle2 className="h-4 w-4 text-[#405B43]" />
                <span>{user?.fullName?.split(' ')[0] || 'Dashboard'}</span>
              </Link>
              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex items-center gap-1 rounded-full border border-[#D8D0BD] px-3 py-1.5 text-xs font-medium text-[#30352F] hover:border-[#293F30] hover:bg-[#E8EDDC] transition-colors"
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
                className="rounded-full px-4 py-1.5 text-xs font-semibold text-[#293F30] hover:bg-[#E8EDDC] transition-colors"
              >
                {t.nav.login}
              </Link>
              <Link
                to="/register"
                className="inline-flex items-center gap-1 rounded-full bg-[#405B43] px-4 py-2 text-xs font-semibold text-[#F5F2E8] hover:bg-[#293F30] transition-colors"
              >
                <span>{t.nav.register}</span>
                <ArrowUpRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          )}

          {!showSidebarToggle && (
            <button
              type="button"
              onClick={() => setMobileMenuOpen((v) => !v)}
              className="inline-flex xl:hidden items-center justify-center rounded-full border border-[#B7C5A5] p-2 text-[#293F30] hover:bg-[#DCE3C8]"
              aria-label="Toggle public navigation"
            >
              {mobileMenuOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </button>
          )}
        </div>
      </div>

      {/* Mobile & Tablet Drawer for Public Links */}
      {mobileMenuOpen && !showSidebarToggle && (
        <div className="border-t border-[#B7C5A5]/70 bg-[#F5F2E8] px-4 py-5 xl:hidden">
          <nav className="grid gap-2" aria-label="Mobile public navigation">
            {publicLinks.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                onClick={() => setMobileMenuOpen(false)}
                className={({ isActive }) =>
                  `rounded-xl px-4 py-2.5 text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-[#DCE3C8] font-semibold text-[#293F30]'
                      : 'text-[#30352F] hover:bg-[#E8EDDC]'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
            {!isAuthenticated && (
              <div className="mt-3 flex gap-2 pt-3 border-t border-[#D8D0BD]">
                <Link
                  to="/login"
                  onClick={() => setMobileMenuOpen(false)}
                  className="flex-1 rounded-full border border-[#405B43] py-2.5 text-center text-xs font-semibold text-[#293F30]"
                >
                  {t.nav.login}
                </Link>
                <Link
                  to="/register"
                  onClick={() => setMobileMenuOpen(false)}
                  className="flex-1 rounded-full bg-[#405B43] py-2.5 text-center text-xs font-semibold text-[#F5F2E8]"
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
