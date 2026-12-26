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
      .then((res) => setApplications(res.items || res.applications || []))
      .catch(() => setApplications([]))
      .finally(() => setLoading(false));
  }, []);

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-[#405B43]">
              Status &amp; Milestones
            </p>
            <h1 className="font-heading mt-1 text-3xl font-extrabold uppercase text-[#293F30] sm:text-4xl">
              Application Progress Tracker
            </h1>
            <p className="text-sm text-[#30352F]/80">
              Monitor verification stages, nodal approvals, and DBT disbursement timelines.
            </p>
          </div>
          <Link
            to="/apply"
            className="rounded-full bg-[#405B43] px-5 py-2.5 text-xs font-semibold text-[#F5F2E8] hover:bg-[#293F30]"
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
                className="rounded-2xl border border-[#B7C5A5] bg-[#F5F2E8] p-6 space-y-5"
              >
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#D8D0BD] pb-4">
                  <div>
                    <span className="text-xs font-bold text-[#405B43]">
                      {app.application_number || app.referenceNumber || app.reference_number}
                    </span>
                    <h2 className="font-heading text-2xl font-bold text-[#293F30]">
                      {app.scheme_name || app.schemeName}
                    </h2>
                  </div>
                  <div className="flex items-center gap-3">
                    <span
                      className={`rounded-full px-3 py-1 text-xs font-bold uppercase ${
                        app.status === 'approved'
                          ? 'bg-[#405B43] text-[#F5F2E8]'
                          : 'bg-[#DCE3C8] text-[#293F30]'
                      }`}
                    >
                      {app.status.replace('_', ' ')}
                    </span>
                    {app.officialUrl && (
                      <a
                        href={app.officialUrl}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-xs font-semibold text-[#405B43] hover:underline"
                      >
                        Portal <ExternalLink className="h-3.5 w-3.5" />
                      </a>
                    )}
                  </div>
                </div>
                <ProgressTracker steps={app.timeline || app.steps || []} />
              </div>
            ))}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
