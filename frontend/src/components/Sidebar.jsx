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
    <div className="flex h-full flex-col justify-between py-5 px-3.5 bg-[#F5F2E8]">
      <div className="space-y-1">
        <div className="mb-4 flex items-center justify-between px-3 lg:hidden">
          <span className="text-[11px] font-bold uppercase tracking-[0.16em] text-[#405B43]">
            Citizen Workspace
          </span>
          <button
            type="button"
            onClick={onClose}
            className="rounded-full p-1 text-[#293F30] hover:bg-[#DCE3C8]"
            aria-label="Close sidebar"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <p className="hidden lg:block px-3 pb-2 text-[10px] font-bold uppercase tracking-[0.18em] text-[#405B43]/80">
          Citizen Workspace
        </p>

        {links.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={onClose}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-[13px] font-medium transition-all ${
                  isActive
                    ? 'bg-[#405B43] text-[#F5F2E8] shadow-xs'
                    : 'text-[#30352F] hover:bg-[#E8EDDC] hover:text-[#293F30]'
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </div>

      <div className="mt-6 rounded-2xl border border-[#B7C5A5] bg-[#E8EDDC] p-4 text-xs text-[#293F30]">
        <p className="font-semibold">Official Verification</p>
        <p className="mt-1 text-[#30352F]/85 leading-relaxed">
          Always confirm final submissions on official{' '}
          <code className="font-mono font-semibold">.gov.in</code> portals.
        </p>
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden lg:block w-64 shrink-0 border-r border-[#B7C5A5]/70 bg-[#F5F2E8]">
        {navContent}
      </aside>

      {open && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-[#293F30]/35 backdrop-blur-xs"
            onClick={onClose}
            aria-hidden="true"
          />
          <aside className="relative z-10 w-68 max-w-xs border-r border-[#B7C5A5] bg-[#F5F2E8] shadow-2xl">
            {navContent}
          </aside>
        </div>
      )}
    </>
  );
}
