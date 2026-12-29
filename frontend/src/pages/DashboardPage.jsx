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
import {
  applicationService,
  documentService,
  schemeService,
} from '../services/domainServices';

export default function DashboardPage() {
  const { user } = useAuth();
  const { t } = useLanguage();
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

  return (
    <AppLayout>
      <div className="dashboard-stage space-y-7">
        {/* Welcome Banner */}
        <section className="dashboard-hero relative isolate flex flex-wrap items-center justify-between gap-4 overflow-hidden rounded-[2rem] border border-white/10 bg-[#10243A] p-7 sm:p-10 text-white shadow-[0_28px_70px_-35px_rgba(16,36,58,.75)]">
          <div className="dashboard-orbit pointer-events-none absolute -right-12 -top-28 -z-10 h-96 w-96 rounded-full border border-emerald-100/15" />
          <div className="pointer-events-none absolute inset-0 -z-20 bg-[radial-gradient(ellipse_at_78%_20%,rgba(79,190,157,.34),transparent_40%),linear-gradient(115deg,#10243A_15%,#153B4A_100%)]" />
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.24em] text-emerald-200">
              {t.nav.workspace}
            </p>
            <h1 className="font-display mt-2 text-4xl sm:text-5xl text-white">
              {t.dashboard.welcome}
            </h1>
            <p className="mt-1.5 text-sm text-[#E8F1FA]">
              Namaste, <span className="font-semibold text-white">{displayName}</span>
              {locationParts ? ` • ${locationParts}` : ''}
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5">
            <Link
              to="/documents/upload"
              className="inline-flex items-center gap-1.5 rounded-full border border-white/25 bg-white/10 px-4 py-2 text-xs font-semibold text-white hover:bg-white/20 transition-colors"
            >
              <FileUp className="h-4 w-4 text-[#A9DCC7]" /> {t.dashboard.uploadDoc}
            </Link>
            <Link
              to="/assistant"
              className="inline-flex items-center gap-1.5 rounded-full bg-[#A9DCC7] px-4 py-2 text-xs font-semibold text-[#10243A] hover:bg-white transition-colors"
            >
              <Bot className="h-4 w-4" /> {t.nav.assistant}
            </Link>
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
              { label: 'Vault Documents', value: stats.docs, icon: FileCheck2, to: '/documents/history' },
              { label: 'Indexed Welfare Schemes', value: stats.schemesTotal.toLocaleString(), icon: Compass, to: '/schemes' },
              { label: 'Application Drafts', value: stats.apps, icon: Activity, to: '/apply' },
              { label: 'Voice & AI Copilot', value: 'EN • HI • TE', icon: Mic, to: '/voice' },
            ].map((card) => {
              const Icon = card.icon;
              return (
                <Link
                  key={card.label}
                  to={card.to}
              className="dashboard-card group rounded-3xl border border-emerald-100/10 bg-[#0F4548] p-5 text-white shadow-[0_16px_36px_-28px_rgba(0,0,0,.75)] hover:-translate-y-1 hover:border-emerald-100/30 hover:bg-[#124F51] hover:shadow-[0_24px_42px_-28px_rgba(0,0,0,.8)] transition-all duration-500"
                >
                  <div className="flex items-center justify-between text-xs font-medium text-emerald-50/65">
                    <span>{card.label}</span>
                    <Icon className="h-4 w-4 text-emerald-200" />
                  </div>
                  <p className="font-display mt-3 text-3xl text-white">{card.value}</p>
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
                className="flex items-start justify-between rounded-2xl border border-emerald-100/10 bg-[#0F4548] p-4 text-white transition duration-300 hover:-translate-y-0.5 hover:border-emerald-100/25 hover:bg-[#124F51]"
              >
                <div>
                  <p className="text-sm font-semibold text-white">{qa.title}</p>
                  <p className="mt-0.5 text-xs text-emerald-50/60">{qa.desc}</p>
                </div>
                <Icon className="h-4 w-4 text-emerald-200 shrink-0 mt-0.5" />
              </Link>
            );
          })}
        </section>

        {/* Live Schemes & Applications */}
        <div className="grid gap-6 lg:grid-cols-2">
          <section className="dashboard-panel rounded-3xl border border-emerald-100/10 bg-[#0F4548] p-6 text-white space-y-4 shadow-[0_20px_55px_-40px_rgba(0,0,0,.8)]">
            <div className="flex items-center justify-between">
              <h2 className="font-display text-2xl text-white">Verified Schemes</h2>
              <Link to="/schemes" className="text-xs font-semibold text-emerald-200 hover:text-white inline-flex items-center gap-1">
                Browse all <ArrowUpRight className="h-3.5 w-3.5" />
              </Link>
            </div>
            {recentSchemes.length === 0 ? (
              <p className="text-sm text-[#607184]">No schemes loaded yet.</p>
            ) : (
              <div className="space-y-2.5">
                {recentSchemes.map((s) => (
                  <Link
                    key={s.id}
                    to={`/schemes/${s.slug || s.id}`}
                    className="block rounded-2xl border border-white/10 bg-[#0A363B] p-3.5 hover:border-emerald-100/25 transition-colors"
                  >
                    <p className="text-sm font-semibold text-white">{s.name}</p>
                    <p className="mt-0.5 text-xs text-emerald-50/55 line-clamp-1">
                      {s.level || 'Central'} • {s.category || 'Welfare'}
                    </p>
                  </Link>
                ))}
              </div>
            )}
          </section>

          <section className="dashboard-panel rounded-3xl border border-emerald-100/10 bg-[#0F4548] p-6 text-white space-y-4 shadow-[0_20px_55px_-40px_rgba(0,0,0,.8)]">
            <div className="flex items-center justify-between">
              <h2 className="font-display text-2xl text-white">Application Drafts</h2>
              <Link to="/tracker" className="text-xs font-semibold text-emerald-200 hover:text-white inline-flex items-center gap-1">
                Open tracker <ArrowUpRight className="h-3.5 w-3.5" />
              </Link>
            </div>
            {recentApps.length === 0 ? (
              <div className="rounded-2xl border border-white/10 bg-[#0A363B] p-5 text-sm text-emerald-50/65">
                No saved application drafts yet. Open <Link to="/schemes" className="font-semibold text-[#10243A] underline">Schemes</Link> or <Link to="/apply" className="font-semibold text-[#10243A] underline">Smart Apply</Link> to start preparing.
              </div>
            ) : (
              <div className="space-y-2.5">
                {recentApps.map((a) => (
                  <div key={a.id} className="rounded-2xl border border-[#10243A]/10 bg-[#F5F9FC] p-3.5">
                    <div className="flex justify-between text-sm font-semibold text-[#10243A]">
                      <span>{a.scheme_name || a.schemeName}</span>
                    <span className="font-mono text-xs uppercase text-emerald-200">{a.status}</span>
                    </div>
                  <p className="mt-0.5 font-mono text-xs text-emerald-50/50">{a.application_number || a.referenceNumber}</p>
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
