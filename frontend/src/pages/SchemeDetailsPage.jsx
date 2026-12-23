import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { ExternalLink, CheckCircle2, ClipboardList, FileEdit, ArrowLeft } from 'lucide-react';
import AppLayout from '../components/AppLayout';
import { SkeletonCard } from '../components/Skeleton';
import { schemeService } from '../services/domainServices';

export default function SchemeDetailsPage() {
  const { id } = useParams();
  const [scheme, setScheme] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    schemeService
      .getSchemeById(id)
      .then((res) => setScheme(res.scheme))
      .finally(() => setLoading(false));
  }, [id]);

  return (
    <AppLayout>
      {loading ? (
        <SkeletonCard />
      ) : !scheme ? (
        <div className="rounded-2xl bg-white p-8 text-center border border-slate-200">
          <p className="text-sm font-semibold text-slate-700">Scheme not found.</p>
          <Link to="/schemes" className="mt-3 inline-block text-xs font-bold text-teal-700">
            Back to Schemes
          </Link>
        </div>
      ) : (
        <div className="space-y-6">
          <Link
            to="/schemes"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-navy-800"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Scheme Discovery
          </Link>

          <div className="rounded-3xl border border-slate-200 bg-white p-6 sm:p-8 shadow-2xs space-y-6">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <span className="rounded-lg bg-navy-800 px-3 py-1 text-xs font-bold text-white">
                    {scheme.code}
                  </span>
                  <span className="rounded-full bg-teal-50 px-3 py-1 text-xs font-semibold text-teal-700">
                    {scheme.level} • {scheme.state}
                  </span>
                </div>
                <h1 className="mt-3 text-2xl font-extrabold text-slate-900">{scheme.name}</h1>
                <p className="text-sm text-slate-500">{scheme.ministry}</p>
              </div>
              <a
                href={scheme.officialUrl}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-xl border border-teal-200 bg-teal-50 px-4 py-2 text-xs font-bold text-teal-800 hover:bg-teal-100"
              >
                Official Government Portal <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </div>

            <div className="rounded-2xl bg-slate-50 p-5">
              <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500">
                Benefit &amp; Overview
              </h2>
              <p className="mt-2 text-sm font-semibold text-navy-800">{scheme.benefitSummary}</p>
              <p className="mt-2 text-sm text-slate-600 leading-relaxed">{scheme.description}</p>
            </div>

            <div className="grid gap-6 md:grid-cols-2">
              <div className="rounded-2xl border border-slate-200 p-5">
                <h3 className="text-sm font-bold text-slate-900">Eligibility Summary</h3>
                <p className="mt-2 text-sm text-slate-600">{scheme.eligibilitySummary}</p>
                <p className="mt-3 text-xs text-slate-500">
                  Max Annual Income Limit:{' '}
                  <span className="font-bold text-slate-800">
                    ₹{scheme.eligibilityRules.maxIncome.toLocaleString('en-IN')}
                  </span>
                </p>
              </div>

              <div className="rounded-2xl border border-slate-200 p-5">
                <h3 className="text-sm font-bold text-slate-900">Required Documents</h3>
                <ul className="mt-2 space-y-1.5">
                  {scheme.requiredDocuments.map((doc) => (
                    <li key={doc} className="flex items-center gap-2 text-xs text-slate-700">
                      <CheckCircle2 className="h-4 w-4 text-teal-600 shrink-0" />
                      <span>{doc}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            <div className="flex flex-wrap gap-3 border-t border-slate-100 pt-4">
              <Link
                to={`/checklist?scheme=${scheme.id}`}
                className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-xs font-bold text-navy-800 hover:bg-slate-50"
              >
                <ClipboardList className="h-4 w-4 text-teal-600" /> Generate Document Checklist
              </Link>
              <Link
                to={`/apply?scheme=${scheme.id}`}
                className="inline-flex items-center gap-2 rounded-xl bg-navy-800 px-5 py-2.5 text-xs font-bold text-white hover:bg-navy-700"
              >
                <FileEdit className="h-4 w-4 text-saffron-500" /> Start Smart Application
              </Link>
            </div>
          </div>
        </div>
      )}
    </AppLayout>
  );
}
