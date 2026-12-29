import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  FileCheck2,
  Compass,
  Activity,
  Bot,
  ArrowUpRight,
  FileUp,
  CheckCircle2,
  Mic,
  FileSpreadsheet,
} from 'lucide-react';
import AppLayout from '../components/AppLayout';
import { SkeletonCard } from '../components/Skeleton';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import schemesHero from '../assets/government-schemes-hero.webp';
import {
  applicationService,
  documentService,
  schemeService,
} from '../services/domainServices';

export default function DashboardPage() {
  const { user } = useAuth();
  const { t, language } = useLanguage();
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState({ docs: 0, schemesTotal: 0, apps: 0 });
  const [recentApps, setRecentApps] = useState([]);
  const [recentSchemes, setRecentSchemes] = useState([]);

  useEffect(() => {
    let active = true;
    Promise.allSettled([
      documentService.getDocuments(),
      schemeService.getSchemes({ page_size: 6 }),
      applicationService.getApplications(),
    ])
      .then(([docRes, schemeRes, appRes]) => {
        if (!active) return;
        const docs = docRes.status === 'fulfilled'
          ? (docRes.value?.items || docRes.value?.documents || [])
          : [];
        const schemes = schemeRes.status === 'fulfilled'
          ? (schemeRes.value?.items || schemeRes.value?.schemes || [])
          : [];
        const schemesTotal = schemeRes.status === 'fulfilled'
          ? (schemeRes.value?.total ?? schemes.length)
          : 0;
        const apps = appRes.status === 'fulfilled'
          ? (appRes.value?.items || appRes.value?.applications || [])
          : [];

        setStats({ docs: docs.length, schemesTotal, apps: apps.length });
        setRecentApps(apps.slice(0, 3));
        setRecentSchemes(schemes.slice(0, 3));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const displayName = user?.full_name || user?.fullName || user?.email?.split('@')[0] || 'Citizen';
  const locationParts = [user?.district, user?.state].filter(Boolean).join(', ');
  const dashboardHeading = {
    en: 'Government schemes. One clear next step.',
    hi: 'सरकारी योजनाएँ। अगला कदम साफ़।',
    te: 'ప్రభుత్వ పథకాలు. తదుపరి అడుగు స్పష్టం.',
  }[language] || 'Government schemes. One clear next step.';

  return (
    <AppLayout>
      <div className="dashboard-stage space-y-7">
        {/* Welcome Banner */}
        <section className="dashboard-hero relative isolate grid overflow-hidden rounded-[2rem] bg-[#14233D] text-white shadow-[0_28px_70px_-35px_rgba(16,36,58,.75)] lg:grid-cols-[1.05fr_.95fr]">
          <div className="relative z-10 flex flex-col justify-center p-7 sm:p-10 lg:p-12">
            <p className="font-mono text-[11px] uppercase tracking-[0.24em] text-[#F0B56C]">Your government scheme desk</p>
            <h1 className="font-display mt-3 max-w-xl text-4xl leading-[1.04] sm:text-5xl">{dashboardHeading}</h1>
            <p className="mt-3 text-sm text-[#D6DCE6]">Namaste, <span className="font-semibold text-white">{displayName}</span>{locationParts ? ` · ${locationParts}` : ''}</p>
            <p className="mt-4 max-w-lg text-sm leading-6 text-[#C4CCDA]">Explore public support, organize your certificates, and prepare application details with a little more clarity.</p>
            <div className="mt-7 flex flex-wrap gap-2.5">
            <Link
              to="/documents/upload"
              className="inline-flex items-center gap-1.5 rounded-full border border-white/25 bg-white/[.06] px-4 py-2.5 text-xs font-semibold text-white hover:bg-white/15 transition-colors"
            >
              <FileUp className="h-4 w-4 text-[#F0B56C]" /> {t.dashboard.uploadDoc}
            </Link>
            <Link
              to="/assistant"
              className="inline-flex items-center gap-1.5 rounded-full bg-[#E8874B] px-4 py-2.5 text-xs font-bold text-[#17243A] hover:bg-[#F3B56D] transition-colors"
            >
              <Bot className="h-4 w-4" /> {t.nav.assistant}
            </Link>
          </div>
          </div>
          <div className="dashboard-hero-art relative min-h-[260px] overflow-hidden sm:min-h-[320px] lg:min-h-full">
            <img src={schemesHero} alt="A government application folder with an embossed map of India" className="absolute inset-0 h-full w-full object-cover object-center" />
            <div className="absolute inset-0 bg-gradient-to-r from-[#14233D] via-[#14233D]/20 to-transparent" />
            <div className="absolute bottom-5 right-5 rounded-xl border border-white/20 bg-[#14233D]/75 px-4 py-3 text-xs text-white backdrop-blur-md sm:bottom-8 sm:right-8">
              <span className="block text-[10px] font-bold uppercase tracking-[.16em] text-[#F0B56C]">Central · State · Scholarships</span>
              <span className="mt-1 block font-display text-lg">Find support that fits.</span>
            </div>
          </div>
        </section>

        {/* Live Metrics */}
        {loading ? (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <SkeletonCard />
            <SkeletonCard />
            <SkeletonCard />
            <SkeletonCard />
          </div>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { label: 'Documents in your vault', value: stats.docs, icon: FileCheck2, to: '/documents/history', tint: 'bg-[#E8EEF6] text-[#234878]', iconTint: 'bg-[#D3DFEF] text-[#234878]' },
              { label: 'Government scheme records', value: stats.schemesTotal.toLocaleString(), icon: Compass, to: '/schemes', tint: 'bg-[#F7E7CF] text-[#68421F]', iconTint: 'bg-[#F0D4AC] text-[#8A5427]' },
              { label: 'Application drafts', value: stats.apps, icon: Activity, to: '/apply', tint: 'bg-[#E8E2F0] text-[#4F3B68]', iconTint: 'bg-[#D8CBE8] text-[#5F477C]' },
              { label: 'Voice & AI assistant', value: 'EN · HI · TE', icon: Mic, to: '/voice', tint: 'bg-[#F2DDD5] text-[#713D32]', iconTint: 'bg-[#E9C3B6] text-[#8C4A39]' },
            ].map((card) => {
              const Icon = card.icon;
              return (
                <Link
                  key={card.label}
                  to={card.to}
              className={`dashboard-card group rounded-3xl border border-[#17243A]/[.07] ${card.tint} p-5 shadow-[0_16px_36px_-28px_rgba(23,36,58,.26)] hover:-translate-y-1 hover:shadow-[0_24px_42px_-28px_rgba(23,36,58,.32)] transition-all duration-500`}
                >
                  <div className="flex items-center justify-between text-xs font-semibold opacity-75">
                    <span>{card.label}</span>
                    <span className={`rounded-lg p-2 ${card.iconTint}`}><Icon className="h-4 w-4" /></span>
                  </div>
                  <p className="font-display mt-4 text-3xl">{card.value}</p>
                </Link>
              );
            })}
          </div>
        )}

        {/* Quick Actions */}
        <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { title: 'Check Eligibility', desc: 'Deterministic rule-based matching', to: '/eligibility', icon: CheckCircle2 },
            { title: 'Explore Scholarships', desc: 'Student & merit scholarships', to: '/scholarships', icon: Compass },
            { title: 'Form Assistant', desc: 'Map vault docs to forms', to: '/forms', icon: FileSpreadsheet },
            { title: 'Smart Apply Draft', desc: 'Prepare verified drafts', to: '/apply', icon: FileCheck2 },
          ].map((qa) => {
            const Icon = qa.icon;
            return (
              <Link
                key={qa.to}
                to={qa.to}
              className="flex items-start justify-between rounded-2xl border border-[#D4E0F0] bg-[#FBFDFF] p-4 text-[#17243A] shadow-sm transition duration-300 hover:-translate-y-0.5 hover:border-[#D8A36B] hover:bg-white"
              >
                <div>
                  <p className="text-sm font-semibold text-white">{qa.title}</p>
                  <p className="mt-0.5 text-xs text-[#687385]">{qa.desc}</p>
                </div>
                <Icon className="h-4 w-4 text-[#C96F42] shrink-0 mt-0.5" />
              </Link>
            );
          })}
        </section>

        {/* Live Schemes & Applications */}
        <div className="grid gap-6 lg:grid-cols-2">
          <section className="dashboard-panel rounded-3xl border border-[#D4E0F0] bg-[#FBFDFF] p-6 text-[#17243A] space-y-4 shadow-[0_20px_55px_-40px_rgba(23,36,58,.3)]">
            <div className="flex items-center justify-between">
              <h2 className="font-display text-2xl text-white">Verified Schemes</h2>
              <Link to="/schemes" className="text-xs font-semibold text-[#315995] hover:text-[#C96F42] inline-flex items-center gap-1">
                Browse all <ArrowUpRight className="h-3.5 w-3.5" />
              </Link>
            </div>
            {recentSchemes.length === 0 ? (
              <p className="text-sm text-[#687385]">No scheme records are available right now.</p>
            ) : (
              <div className="space-y-2.5">
                {recentSchemes.map((s) => (
                  <Link
                    key={s.id}
                    to={`/schemes/${s.slug || s.id}`}
                    className="block rounded-2xl border border-[#E8EEF6] bg-[#EAF1FC] p-3.5 hover:border-[#D8A36B] transition-colors"
                  >
                    <p className="text-sm font-semibold text-[#17243A]">{s.name}</p>
                    <p className="mt-0.5 text-xs text-[#687385] line-clamp-1">
                      {s.level || 'Central'} • {s.category || 'Welfare'}
                    </p>
                  </Link>
                ))}
              </div>
            )}
          </section>

          <section className="dashboard-panel rounded-3xl border border-[#D4E0F0] bg-[#FBFDFF] p-6 text-[#17243A] space-y-4 shadow-[0_20px_55px_-40px_rgba(23,36,58,.3)]">
            <div className="flex items-center justify-between">
              <h2 className="font-display text-2xl text-white">Application Drafts</h2>
              <Link to="/tracker" className="text-xs font-semibold text-[#315995] hover:text-[#C96F42] inline-flex items-center gap-1">
                Open tracker <ArrowUpRight className="h-3.5 w-3.5" />
              </Link>
            </div>
            {recentApps.length === 0 ? (
              <div className="rounded-2xl border border-[#E8EEF6] bg-[#EAF1FC] p-5 text-sm text-[#687385]">
                No saved application drafts yet. Open <Link to="/schemes" className="font-semibold text-[#315995] underline">Schemes</Link> or <Link to="/apply" className="font-semibold text-[#315995] underline">Smart Apply</Link> to start preparing.
              </div>
            ) : (
              <div className="space-y-2.5">
                {recentApps.map((a) => (
                  <div key={a.id} className="rounded-2xl border border-[#10243A]/10 bg-[#F5F9FC] p-3.5">
                    <div className="flex justify-between text-sm font-semibold text-[#10243A]">
                      <span>{a.scheme_name || a.schemeName}</span>
                    <span className="font-mono text-xs uppercase text-[#C96F42]">{a.status}</span>
                    </div>
                  <p className="mt-0.5 font-mono text-xs text-[#687385]">{a.application_number || a.referenceNumber}</p>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      </div>
    </AppLayout>
  );
}
