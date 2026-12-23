import { Link, useNavigate } from 'react-router-dom';
import { Menu, ShieldCheck, LogOut, UserCircle2, Sparkles } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import LanguageSelector from './LanguageSelector';

export default function Navbar({ onToggleSidebar, showSidebarToggle = false }) {
  const { isAuthenticated, user, logout } = useAuth();
  const { t } = useLanguage();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <header className="sticky top-0 z-40 bg-white/95 backdrop-blur border-b border-slate-200">
      <div className="gov-tricolor-bar" />
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3">
          {showSidebarToggle && (
            <button
              type="button"
              onClick={onToggleSidebar}
              className="inline-flex items-center justify-center rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Toggle navigation menu"
            >
              <Menu className="h-5 w-5" />
            </button>
          )}
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-navy-800 text-white shadow-sm">
              <ShieldCheck className="h-5 w-5 text-saffron-500" />
            </div>
            <div>
              <span className="block text-base font-extrabold tracking-tight text-navy-800">
                {t.brand}
              </span>
              <span className="hidden sm:block text-[11px] font-medium text-slate-500">
                Citizen Digital Seva Portal
              </span>
            </div>
          </Link>
        </div>

        <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-slate-600">
          <Link to="/schemes" className="hover:text-navy-800 transition-colors">
            {t.nav.schemes}
          </Link>
          <Link to="/eligibility" className="hover:text-navy-800 transition-colors">
            {t.nav.eligibility}
          </Link>
          <Link to="/compare" className="hover:text-navy-800 transition-colors">
            {t.nav.compare}
          </Link>
          <Link
            to="/assistant"
            className="inline-flex items-center gap-1.5 text-teal-700 font-semibold hover:text-teal-800"
          >
            <Sparkles className="h-4 w-4" />
            {t.nav.assistant}
          </Link>
        </nav>

        <div className="flex items-center gap-2.5">
          <LanguageSelector compact />
          {isAuthenticated ? (
            <div className="flex items-center gap-2">
              <Link
                to="/dashboard"
                className="hidden sm:inline-flex items-center gap-2 rounded-lg bg-slate-100 px-3 py-1.5 text-xs font-semibold text-navy-800 hover:bg-slate-200 transition-colors"
              >
                <UserCircle2 className="h-4 w-4 text-teal-600" />
                <span>{user?.fullName?.split(' ')[0] || 'Citizen'}</span>
              </Link>
              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-semibold text-slate-600 hover:bg-rose-50 hover:text-rose-700 hover:border-rose-200 transition-colors"
                aria-label={t.nav.logout}
              >
                <LogOut className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">{t.nav.logout}</span>
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <Link
                to="/login"
                className="rounded-lg px-3 py-1.5 text-xs font-semibold text-navy-800 hover:bg-slate-100 transition-colors"
              >
                {t.nav.login}
              </Link>
              <Link
                to="/register"
                className="rounded-lg bg-navy-800 px-3.5 py-1.5 text-xs font-semibold text-white shadow-xs hover:bg-navy-700 transition-colors"
              >
                {t.nav.register}
              </Link>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
