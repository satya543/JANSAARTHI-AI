import { useEffect, useState } from 'react';
import { ExternalLink, Activity } from 'lucide-react';
import { Link } from 'react-router-dom';
import AppLayout from '../components/AppLayout';
import ProgressTracker from '../components/ProgressTracker';
import { SkeletonList } from '../components/Skeleton';
import EmptyState from '../components/EmptyState';
import { applicationService } from '../services/domainServices';

export default function TrackerPage() {
  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    applicationService
      .getApplications()
      .then((res) => setApplications(res.applications))
      .finally(() => setLoading(false));
  }, []);

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-extrabold text-navy-800">Application Progress Tracker</h1>
            <p className="text-sm text-slate-600">
              Monitor verification stages, nodal approvals, and DBT disbursement timelines.
            </p>
          </div>
          <Link
            to="/apply"
            className="rounded-xl bg-navy-800 px-4 py-2 text-xs font-bold text-white hover:bg-navy-700"
          >
            + New Application
          </Link>
        </div>

        {loading ? (
          <SkeletonList count={2} />
        ) : applications.length === 0 ? (
          <EmptyState
            icon={Activity}
            title="No active applications yet"
            description="Start a Smart Application to track your verification milestones here."
          />
        ) : (
          <div className="space-y-5">
            {applications.map((app) => (
              <div
                key={app.id}
                className="rounded-2xl border border-slate-200 bg-white p-6 shadow-2xs space-y-5"
              >
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
                  <div>
                    <span className="text-xs font-bold text-teal-700">{app.referenceNumber}</span>
                    <h2 className="text-lg font-bold text-slate-900">{app.schemeName}</h2>
                  </div>
                  <div className="flex items-center gap-3">
                    <span
                      className={`rounded-full px-3 py-1 text-xs font-bold uppercase ${
                        app.status === 'approved'
                          ? 'bg-emerald-100 text-emerald-800'
                          : 'bg-amber-100 text-amber-800'
                      }`}
                    >
                      {app.status.replace('_', ' ')}
                    </span>
                    {app.officialUrl && (
                      <a
                        href={app.officialUrl}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-xs font-semibold text-navy-800 hover:underline"
                      >
                        Portal <ExternalLink className="h-3.5 w-3.5" />
                      </a>
                    )}
                  </div>
                </div>
                <ProgressTracker steps={app.steps} />
              </div>
            ))}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
