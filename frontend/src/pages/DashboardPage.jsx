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
  Bell,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';
import AppLayout from '../components/AppLayout';
import DashboardCard from '../components/DashboardCard';
import { SkeletonCard } from '../components/Skeleton';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import {
  applicationService,
  documentService,
  schemeService,
} from '../services/domainServices';

const BENEFIT_CHART_DATA = [
  { name: 'PM-KISAN', benefit: 6000 },
  { name: 'State Rythu', benefit: 14000 },
  { name: 'NSP Scholar', benefit: 35000 },
  { name: 'PMAY-G', benefit: 250000 },
  { name: 'PM-JAY', benefit: 500000 },
];

export default function DashboardPage() {
  const { user } = useAuth();
  const { t } = useLanguage();
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState({ docs: 0, schemes: 0, apps: 0 });
  const [recentApps, setRecentApps] = useState([]);
  const [recentSchemes, setRecentSchemes] = useState([]);

  useEffect(() => {
    Promise.all([
      documentService.getDocuments(),
      schemeService.getSchemes(),
      applicationService.getApplications(),
    ])
      .then(([docRes, schemeRes, appRes]) => {
        setStats({
          docs: docRes.documents.length,
          schemes: schemeRes.schemes.length,
          apps: appRes.applications.length,
        });
        setRecentApps(appRes.applications.slice(0, 3));
        setRecentSchemes(schemeRes.schemes.slice(0, 3));
      })
      .finally(() => setLoading(false));
  }, []);

  return (
    <AppLayout>
      <div className="space-y-7">
        {/* Personalized Welcome Banner */}
        <div className="flex flex-wrap items-center justify-between gap-4 rounded-3xl border border-[#B7C5A5] bg-[#DCE3C8]/75 p-6">
          <div>
            <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-[#405B43]">
              Citizen Workspace
            </p>
            <h1 className="font-heading mt-1 text-3xl font-extrabold uppercase text-[#293F30] sm:text-4xl">
              {t.dashboard.welcome}
            </h1>
            <p className="mt-1 text-sm text-[#30352F]">
              Namaste, <span className="font-semibold text-[#293F30]">{user?.fullName}</span> •{' '}
              {user?.district || 'Guntur'}, {user?.state}
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5">
            <Link
              to="/documents/upload"
              className="inline-flex items-center gap-1.5 rounded-full border border-[#405B43] bg-[#F5F2E8] px-4 py-2 text-xs font-semibold text-[#293F30] hover:bg-[#E8EDDC]"
            >
              <FileUp className="h-4 w-4 text-[#405B43]" /> Upload Document
            </Link>
            <Link
              to="/eligibility"
              className="inline-flex items-center gap-1.5 rounded-full bg-[#405B43] px-5 py-2 text-xs font-semibold text-[#F5F2E8] hover:bg-[#293F30]"
            >
              <CheckCircle2 className="h-4 w-4" /> Check Eligibility
            </Link>
          </div>
        </div>

        {loading ? (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <SkeletonCard />
            <SkeletonCard />
            <SkeletonCard />
            <SkeletonCard />
          </div>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <DashboardCard
              title="Document Readiness"
              value={stats.docs}
              subtitle="Stored in Citizen Vault"
              icon={FileCheck2}
            />
            <DashboardCard
              title="Available Schemes"
              value={stats.schemes}
              subtitle="Central & State"
              icon={Compass}
            />
            <DashboardCard
              title="Active Applications"
              value={stats.apps}
              subtitle="Tracked end-to-end"
              icon={Activity}
            />
            <DashboardCard
              title="AI Assistant"
              value="EN / HI / TE"
              subtitle="Citation-grounded"
              icon={Bot}
            />
          </div>
        )}

        <div className="grid gap-6 lg:grid-cols-12">
          <div className="lg:col-span-7 rounded-2xl border border-[#B7C5A5] bg-[#F5F2E8] p-6">
            <h2 className="font-heading text-2xl font-bold text-[#293F30]">
              Scheme Benefit Potential (INR)
            </h2>
            <p className="text-xs text-[#30352F]/75 mb-4">
              Maximum annual or per-family benefit across key welfare programs
            </p>
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={BENEFIT_CHART_DATA}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#D8D0BD" />
                  <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#293F30' }} />
                  <YAxis tick={{ fontSize: 11, fill: '#293F30' }} />
                  <Tooltip formatter={(v) => `₹${Number(v).toLocaleString('en-IN')}`} />
                  <Bar dataKey="benefit" fill="#405B43" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="lg:col-span-5 space-y-5">
            <div className="rounded-2xl border border-[#B7C5A5] bg-[#F5F2E8] p-5">
              <div className="flex items-center justify-between mb-3">
                <h2 className="font-heading text-xl font-bold text-[#293F30]">
                  Recent Applications
                </h2>
                <Link to="/tracker" className="text-xs font-semibold text-[#405B43] hover:underline">
                  View All
                </Link>
              </div>
              <div className="space-y-2.5">
                {recentApps.map((app) => (
                  <div
                    key={app.id}
                    className="rounded-xl border border-[#D8D0BD] bg-[#E8EDDC]/60 p-3.5 flex items-center justify-between gap-3"
                  >
                    <div>
                      <p className="text-[11px] font-bold text-[#405B43]">{app.referenceNumber}</p>
                      <p className="text-sm font-semibold text-[#293F30]">{app.schemeName}</p>
                    </div>
                    <span className="rounded-full bg-[#DCE3C8] px-2.5 py-0.5 text-[10px] font-bold uppercase text-[#293F30]">
                      {app.status.replace('_', ' ')}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-2xl border border-[#B7C5A5] bg-[#E8EDDC]/80 p-5">
              <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[#405B43]">
                <Bell className="h-3.5 w-3.5" />
                <span>Notifications &amp; Shortcuts</span>
              </div>
              <p className="mt-2 text-xs text-[#30352F] leading-relaxed">
                Verify your Landholding Record OCR scan before submitting new agricultural
                applications.
              </p>
              <Link
                to="/assistant"
                className="mt-4 flex items-center justify-between rounded-full bg-[#405B43] px-4 py-2.5 text-xs font-semibold text-[#F5F2E8] hover:bg-[#293F30]"
              >
                <span>Open AI Assistant</span>
                <ArrowUpRight className="h-4 w-4" />
              </Link>
            </div>
          </div>
        </div>

        {/* Recently Accessed Schemes */}
        <div className="rounded-2xl border border-[#B7C5A5] bg-[#F5F2E8] p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-heading text-2xl font-bold text-[#293F30]">
              Recommended Schemes to Explore
            </h2>
            <Link to="/schemes" className="text-xs font-semibold text-[#405B43] hover:underline">
              Explore Directory
            </Link>
          </div>
          <div className="grid gap-4 md:grid-cols-3">
            {recentSchemes.map((s) => (
              <Link
                key={s.id}
                to={`/schemes/${s.id}`}
                className="rounded-xl border border-[#D8D0BD] bg-[#E8EDDC]/45 p-4 transition-colors hover:border-[#405B43]"
              >
                <span className="text-[11px] font-bold uppercase tracking-wider text-[#405B43]">
                  {s.category}
                </span>
                <p className="font-heading mt-1 text-lg font-bold text-[#293F30]">{s.name}</p>
                <p className="mt-1 text-xs text-[#30352F]/75 line-clamp-2">{s.benefitSummary}</p>
              </Link>
            ))}
          </div>
        </div>
      </div>
    </AppLayout>
  );
}
