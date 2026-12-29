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
  FileSpreadsheet,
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
      ],
    },
    {
      heading: 'Account',
      items: [{ to: '/profile', label: t.nav.profile, icon: Settings }],
    },
  ];

  const navContent = (
    <div className="flex h-full min-h-0 flex-col py-5 px-3.5 bg-[linear-gradient(180deg,#203A66_0%,#172B4D_100%)] text-[#F1F6FF]">
      <div className="sidebar-nav-scroll min-h-0 flex-1 space-y-5 overflow-y-auto overscroll-contain pb-4">
        <div className="flex items-center justify-between px-3 lg:hidden">
          <span className="text-[11px] font-bold uppercase tracking-[0.18em] text-blue-100">
            {t.nav.workspace}
          </span>
          <button
            type="button"
            onClick={onClose}
            className="rounded-full p-1 text-blue-50 hover:bg-white/10"
            aria-label="Close sidebar"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {groups.map((group) => (
          <div key={group.heading} className="space-y-1">
            <p className="px-3 pb-1 text-[10px] font-bold uppercase tracking-[0.18em] text-blue-100/55">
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
                      ? 'bg-[#DCE7F7] text-[#17243A] shadow-[0_10px_28px_-16px_rgba(0,0,0,.55)]'
                  : 'text-[#E7EDF7]/85 hover:bg-white/10 hover:text-white'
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

      <div className="mt-4 shrink-0 rounded-2xl border border-white/10 bg-[#202F49] p-4 text-xs text-[#D9E2EF]/75">
        <div className="flex items-center gap-1.5 font-semibold text-blue-50">
          <ShieldCheck className="h-4 w-4 text-[#D7A45B]" />
          <span className="text-[#F4F8FF]">Official Verification</span>
        </div>
        <p className="mt-1.5 leading-relaxed">{t.nav.officialNotice}</p>
      </div>
    </div>
  );

  return (
    <>
      <aside className="sticky top-[72px] hidden h-[calc(100svh-72px)] w-64 shrink-0 border-r border-white/10 bg-[#172B4D] lg:block">
        {navContent}
      </aside>

      {open && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-[#10243A]/40 backdrop-blur-sm" onClick={onClose} />
          <aside className="relative z-10 h-full w-72 max-w-[85vw] border-r border-white/10 bg-[#172B4D] shadow-2xl">
            {navContent}
          </aside>
        </div>
      )}
    </>
  );
}
