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
      })
      .finally(() => setLoading(false));
  }, []);

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-extrabold text-navy-800">{t.dashboard.welcome}</h1>
            <p className="text-sm text-slate-600">
              Namaste, <span className="font-semibold text-slate-900">{user?.fullName}</span> •{' '}
              {user?.district || 'Guntur'}, {user?.state}
            </p>
          </div>
          <div className="flex gap-2.5">
            <Link
              to="/documents/upload"
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-bold text-navy-800 hover:bg-slate-50"
            >
              <FileUp className="h-4 w-4 text-teal-600" /> Upload Document
            </Link>
            <Link
              to="/eligibility"
              className="inline-flex items-center gap-1.5 rounded-xl bg-navy-800 px-4 py-2 text-xs font-bold text-white hover:bg-navy-700"
            >
              <CheckCircle2 className="h-4 w-4 text-saffron-500" /> Check Eligibility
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
              title="Uploaded Documents"
              value={stats.docs}
              subtitle="In Citizen Vault"
              icon={FileCheck2}
              accent="teal"
            />
            <DashboardCard
              title="Available Schemes"
              value={stats.schemes}
              subtitle="Central & State"
              icon={Compass}
              accent="navy"
            />
            <DashboardCard
              title="Active Applications"
              value={stats.apps}
              subtitle="Tracked end-to-end"
              icon={Activity}
              accent="saffron"
            />
            <DashboardCard
              title="AI Assistant"
              value="EN / HI / TE"
              subtitle="Ready for queries"
              icon={Bot}
              accent="emerald"
            />
          </div>
        )}

        <div className="grid gap-6 lg:grid-cols-12">
          <div className="lg:col-span-7 rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
            <h2 className="text-base font-bold text-slate-900">
              Scheme Benefit Potential (INR)
            </h2>
            <p className="text-xs text-slate-500 mb-4">
              Maximum annual or per-family benefit across key welfare programs
            </p>
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={BENEFIT_CHART_DATA}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(v) => `₹${Number(v).toLocaleString('en-IN')}`} />
                  <Bar dataKey="benefit" fill="#0d9488" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="lg:col-span-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-base font-bold text-slate-900">Recent Applications</h2>
              <Link to="/tracker" className="text-xs font-semibold text-teal-700 hover:underline">
                View All
              </Link>
            </div>
            <div className="space-y-3">
              {recentApps.map((app) => (
                <div
                  key={app.id}
                  className="rounded-xl border border-slate-100 bg-slate-50 p-3.5 flex items-center justify-between gap-3"
                >
                  <div>
                    <p className="text-xs font-bold text-navy-800">{app.referenceNumber}</p>
                    <p className="text-sm font-semibold text-slate-900">{app.schemeName}</p>
                  </div>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold uppercase ${
                      app.status === 'approved'
                        ? 'bg-emerald-100 text-emerald-800'
                        : 'bg-amber-100 text-amber-800'
                    }`}
                  >
                    {app.status.replace('_', ' ')}
                  </span>
                </div>
              ))}
            </div>
            <Link
              to="/assistant"
              className="mt-4 flex items-center justify-between rounded-xl bg-navy-800 px-4 py-3 text-xs font-bold text-white hover:bg-navy-700"
            >
              <span>Ask AI Assistant about your applications</span>
              <ArrowUpRight className="h-4 w-4 text-saffron-500" />
            </Link>
          </div>
        </div>
      </div>
    </AppLayout>
  );
}
