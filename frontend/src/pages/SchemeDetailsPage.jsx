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
        <div className="rounded-2xl bg-[#F5F2E8] p-8 text-center border border-[#B7C5A5]">
          <p className="text-sm font-semibold text-[#293F30]">Scheme not found.</p>
          <Link to="/schemes" className="mt-3 inline-block text-xs font-bold text-[#405B43]">
            Back to Schemes
          </Link>
        </div>
      ) : (
        <div className="space-y-6">
          <Link
            to="/schemes"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#405B43] hover:text-[#293F30]"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Scheme Discovery
          </Link>

          <div className="rounded-3xl border border-[#B7C5A5] bg-[#F5F2E8] p-6 sm:p-8 space-y-6">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <span className="rounded-full bg-[#405B43] px-3 py-1 text-xs font-bold text-[#F5F2E8]">
                    {scheme.code}
                  </span>
                  <span className="rounded-full bg-[#DCE3C8] px-3 py-1 text-xs font-semibold text-[#293F30]">
                    {scheme.level} • {scheme.state}
                  </span>
                </div>
                <h1 className="font-heading mt-3 text-3xl font-extrabold uppercase text-[#293F30] sm:text-4xl">
                  {scheme.name}
                </h1>
                <p className="text-sm text-[#30352F]/75">{scheme.ministry}</p>
              </div>
              <a
                href={scheme.officialUrl}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-full border border-[#405B43] bg-[#E8EDDC] px-4 py-2 text-xs font-bold text-[#293F30] hover:bg-[#DCE3C8]"
              >
                Official Government Portal <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </div>

            <div className="rounded-2xl border border-[#D8D0BD] bg-[#E8EDDC]/65 p-5">
              <h2 className="text-[11px] font-bold uppercase tracking-[0.14em] text-[#405B43]">
                Benefit &amp; Overview
              </h2>
              <p className="mt-2 text-sm font-semibold text-[#293F30]">{scheme.benefitSummary}</p>
              <p className="mt-2 text-sm text-[#30352F] leading-relaxed">{scheme.description}</p>
            </div>

            <div className="grid gap-6 md:grid-cols-2">
              <div className="rounded-2xl border border-[#B7C5A5] bg-white/60 p-5">
                <h3 className="font-heading text-xl font-bold text-[#293F30]">
                  Eligibility Summary
                </h3>
                <p className="mt-2 text-sm text-[#30352F]">{scheme.eligibilitySummary}</p>
                <p className="mt-3 text-xs text-[#30352F]/75">
                  Max Annual Income Limit:{' '}
                  <span className="font-bold text-[#293F30]">
                    ₹{scheme.eligibilityRules.maxIncome.toLocaleString('en-IN')}
                  </span>
                </p>
              </div>

              <div className="rounded-2xl border border-[#B7C5A5] bg-white/60 p-5">
                <h3 className="font-heading text-xl font-bold text-[#293F30]">
                  Required Documents
                </h3>
                <ul className="mt-2 space-y-1.5">
                  {scheme.requiredDocuments.map((doc) => (
                    <li key={doc} className="flex items-center gap-2 text-xs text-[#30352F]">
                      <CheckCircle2 className="h-4 w-4 text-[#405B43] shrink-0" />
                      <span>{doc}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            <div className="flex flex-wrap gap-3 border-t border-[#D8D0BD] pt-4">
              <Link
                to={`/checklist?scheme=${scheme.id}`}
                className="inline-flex items-center gap-2 rounded-full border border-[#405B43] bg-[#F5F2E8] px-5 py-2.5 text-xs font-bold text-[#293F30] hover:bg-[#DCE3C8]"
              >
                <ClipboardList className="h-4 w-4 text-[#405B43]" /> Generate Document Checklist
              </Link>
              <Link
                to={`/apply?scheme=${scheme.id}`}
                className="inline-flex items-center gap-2 rounded-full bg-[#405B43] px-6 py-2.5 text-xs font-bold text-[#F5F2E8] hover:bg-[#293F30]"
              >
                <FileEdit className="h-4 w-4" /> Start Smart Application
              </Link>
            </div>
          </div>
        </div>
      )}
    </AppLayout>
  );
}
