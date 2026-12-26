import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  FileUp,
  Bot,
  Mic,
  MessageSquareText,
  Compass,
  GraduationCap,
  CheckCircle2,
  ClipboardList,
  FileEdit,
  FileSpreadsheet,
  Activity,
  GitCompare,
  History,
  Settings,
  X,
  ShieldCheck,
} from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';

export default function Sidebar({ open, onClose }) {
  const { t } = useLanguage();

  const groups = [
    {
      heading: t.nav.workspace,
      items: [{ to: '/dashboard', label: t.nav.dashboard, icon: LayoutDashboard }],
    },
    {
      heading: 'Citizen Vault',
      items: [
        { to: '/documents/upload', label: t.nav.upload, icon: FileUp },
        { to: '/documents/history', label: t.nav.history, icon: History },
      ],
    },
    {
      heading: 'AI & Discovery',
      items: [
        { to: '/assistant', label: t.nav.assistant, icon: Bot },
        { to: '/voice', label: 'Voice Assistant', icon: Mic },
        { to: '/assistant/history', label: t.nav.chatHistory, icon: MessageSquareText },
        { to: '/schemes', label: t.nav.schemes, icon: Compass },
        { to: '/scholarships', label: 'Scholarships', icon: GraduationCap },
        { to: '/compare', label: t.nav.compare, icon: GitCompare },
      ],
    },
    {
      heading: 'Applications',
      items: [
        { to: '/eligibility', label: t.nav.eligibility, icon: CheckCircle2 },
        { to: '/forms', label: 'Form Assistant', icon: FileSpreadsheet },
        { to: '/checklist', label: t.nav.checklist, icon: ClipboardList },
        { to: '/apply', label: t.nav.apply, icon: FileEdit },
        { to: '/tracker', label: t.nav.tracker, icon: Activity },
      ],
    },
    {
      heading: 'Account',
      items: [{ to: '/profile', label: t.nav.profile, icon: Settings }],
    },
  ];

  const navContent = (
    <div className="flex h-full flex-col justify-between py-5 px-3.5 bg-[#FFFFFF] overflow-y-auto">
      <div className="space-y-5">
        <div className="flex items-center justify-between px-3 lg:hidden">
          <span className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#173A32]">
            {t.nav.workspace}
          </span>
          <button
            type="button"
            onClick={onClose}
            className="rounded-full p-1 text-[#173A32] hover:bg-[#EAE8DF]"
            aria-label="Close sidebar"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {groups.map((group) => (
          <div key={group.heading} className="space-y-1">
            <p className="px-3 pb-1 text-[10px] font-bold uppercase tracking-[0.18em] text-[#52605B]">
              {group.heading}
            </p>
            {group.items.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === '/assistant' || item.to === '/schemes'}
                  onClick={onClose}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-xl px-3 py-2 text-[13px] font-medium transition-all ${
                      isActive
                        ? 'bg-[#173A32] text-[#F7F5ED] shadow-sm'
                        : 'text-[#52605B] hover:bg-[#EAE8DF] hover:text-[#173A32]'
                    }`
                  }
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <span>{item.label}</span>
                </NavLink>
              );
            })}
          </div>
        ))}
      </div>

      <div className="mt-6 rounded-2xl border border-[#DCE8D8] bg-[#F7F5ED] p-4 text-xs text-[#52605B]">
        <div className="flex items-center gap-1.5 font-semibold text-[#173A32]">
          <ShieldCheck className="h-4 w-4 text-[#245B4A]" />
          <span>Official Verification</span>
        </div>
        <p className="mt-1.5 leading-relaxed">{t.nav.officialNotice}</p>
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden lg:block w-64 shrink-0 border-r border-[#173A32]/12 bg-white">
        {navContent}
      </aside>

      {open && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-[#173A32]/40 backdrop-blur-sm" onClick={onClose} />
          <aside className="relative z-10 w-72 max-w-[85vw] border-r border-[#173A32]/12 bg-white shadow-2xl">
            {navContent}
          </aside>
        </div>
      )}
    </>
  );
}
