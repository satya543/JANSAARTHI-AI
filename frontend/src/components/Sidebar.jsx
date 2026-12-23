import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  FileUp,
  Bot,
  Compass,
  CheckCircle2,
  ClipboardList,
  FileEdit,
  Activity,
  GitCompare,
  History,
  Settings,
  X,
} from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';

export default function Sidebar({ open, onClose }) {
  const { t } = useLanguage();

  const links = [
    { to: '/dashboard', label: t.nav.dashboard, icon: LayoutDashboard },
    { to: '/schemes', label: t.nav.schemes, icon: Compass },
    { to: '/eligibility', label: t.nav.eligibility, icon: CheckCircle2 },
    { to: '/documents/upload', label: t.nav.upload, icon: FileUp },
    { to: '/documents/history', label: t.nav.history, icon: History },
    { to: '/assistant', label: t.nav.assistant, icon: Bot },
    { to: '/checklist', label: t.nav.checklist, icon: ClipboardList },
    { to: '/apply', label: t.nav.apply, icon: FileEdit },
    { to: '/tracker', label: t.nav.tracker, icon: Activity },
    { to: '/compare', label: t.nav.compare, icon: GitCompare },
    { to: '/profile', label: t.nav.profile, icon: Settings },
  ];

  const navContent = (
    <div className="flex h-full flex-col justify-between py-4 px-3">
      <div className="space-y-1">
        <div className="mb-3 flex items-center justify-between px-3 lg:hidden">
          <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
            Citizen Menu
          </span>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1 text-slate-500 hover:bg-slate-100"
            aria-label="Close sidebar"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        {links.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={onClose}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-navy-800 text-white shadow-xs'
                    : 'text-slate-600 hover:bg-slate-100 hover:text-navy-800'
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </div>

      <div className="mt-6 rounded-xl border border-teal-100 bg-teal-50/70 p-3 text-xs text-teal-900">
        <p className="font-semibold">Official Verification</p>
        <p className="mt-1 text-teal-700 leading-relaxed">
          Always verify final submission links on official <code className="font-mono">.gov.in</code> portals.
        </p>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 border-r border-slate-200 bg-white">
        {navContent}
      </aside>

      {/* Mobile Drawer */}
      {open && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/40 backdrop-blur-xs"
            onClick={onClose}
            aria-hidden="true"
          />
          <aside className="relative z-10 w-68 max-w-xs bg-white shadow-xl">
            {navContent}
          </aside>
        </div>
      )}
    </>
  );
}
