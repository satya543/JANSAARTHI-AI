import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  ExternalLink,
  CheckCircle2,
  ClipboardList,
  FileEdit,
  ArrowLeft,
  ShieldCheck,
  GitCompare,
  AlertCircle,
} from 'lucide-react';
import AppLayout from '../components/AppLayout';
import { SkeletonCard } from '../components/Skeleton';
import { schemeService } from '../services/domainServices';

export default function SchemeDetailsPage() {
  const { id } = useParams();
  const [scheme, setScheme] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');
    schemeService
      .getSchemeById(id)
      .then((res) => {
        if (!active) return;
        setScheme(res?.scheme || res || null);
      })
      .catch((err) => {
        if (active) setError(err?.message || 'Could not load scheme details from the database.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [id]);

  const officialUrl = scheme?.official_url || scheme?.application_url || scheme?.officialUrl || '';
  const sourceUrl = scheme?.source_url || '';
  const benefitSummary = scheme?.benefit_summary || scheme?.benefitSummary || '';
  const description = scheme?.description || '';
  const docs = Array.isArray(scheme?.required_documents)
    ? scheme.required_documents
    : Array.isArray(scheme?.requiredDocuments)
      ? scheme.requiredDocuments
      : [];
  const missingFields = Array.isArray(scheme?.missing_fields) ? scheme.missing_fields : [];
  const criteria = scheme?.eligibility_criteria || scheme?.eligibilityRules || {};

  return (
    <AppLayout>
      {loading ? (
        <SkeletonCard />
      ) : error || !scheme ? (
        <div className="rounded-2xl bg-white p-8 text-center border border-[#10243A]/15 space-y-2">
          <AlertCircle className="mx-auto h-6 w-6 text-[#B91C1C]" />
          <p className="text-sm font-semibold text-[#10243A]">{error || 'Scheme not found.'}</p>
          <Link to="/schemes" className="mt-2 inline-block text-xs font-bold text-[#245B9B] hover:underline">
            Back to Schemes Explorer
          </Link>
        </div>
      ) : (
        <div className="space-y-6">
          <Link
            to="/schemes"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#245B9B] hover:text-[#10243A]"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Scheme Discovery
          </Link>

          <div className="rounded-3xl border border-[#10243A]/12 bg-white p-6 sm:p-8 shadow-sm space-y-6">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="space-y-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded-full bg-[#10243A] px-3 py-1 text-xs font-bold text-white">
                    {scheme.category || 'Government Scheme'}
                  </span>
                  <span className="rounded-full bg-[#E8F1FA] px-3 py-1 text-xs font-semibold text-[#245B9B]">
                    {(scheme.level || 'Central').toUpperCase()} • {scheme.state || 'All India'}
                  </span>
                  {scheme.source_name && (
                    <span className="inline-flex items-center gap-1 rounded-full bg-[#E6F4EF] px-3 py-1 text-[11px] font-semibold text-[#176B52]">
                      <ShieldCheck className="h-3.5 w-3.5" /> Source: {scheme.source_name}
                    </span>
                  )}
                </div>
                <h1 className="font-display text-3xl text-[#10243A] sm:text-4xl">
                  {scheme.name}
                </h1>
                {scheme.ministry && (
                  <p className="text-sm text-[#607184]">{scheme.ministry}</p>
                )}
              </div>

              <div className="flex flex-wrap gap-2">
                {officialUrl && (
                  <a
                    href={officialUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 rounded-full bg-[#176B52] px-4 py-2 text-xs font-bold text-white hover:bg-[#125541]"
                  >
                    Official Portal <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                )}
                <Link
                  to={`/schemes/${scheme.id}/prepare`}
                  className="inline-flex items-center gap-1.5 rounded-full bg-[#10243A] px-4 py-2 text-xs font-bold text-white hover:bg-[#245B9B]"
                >
                  <ClipboardList className="h-3.5 w-3.5 text-[#A9DCC7]" /> Application Preparation Workspace
                </Link>
                {sourceUrl && (
                  <a
                    href={sourceUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 rounded-full border border-[#10243A]/20 bg-[#F5F9FC] px-4 py-2 text-xs font-semibold text-[#10243A] hover:bg-[#E8F1FA]"
                  >
                    Source Reference <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                )}
              </div>
            </div>

            <div className="rounded-2xl border border-[#10243A]/10 bg-[#F5F9FC] p-5 space-y-2">
              <h2 className="text-[11px] font-bold uppercase tracking-[0.14em] text-[#245B9B]">
                Benefit &amp; Overview
              </h2>
              {benefitSummary && (
                <p className="text-sm font-semibold text-[#10243A]">{benefitSummary}</p>
              )}
              <p className="text-sm text-[#334155] leading-relaxed whitespace-pre-wrap">
                {description || 'Detailed description is not currently published in the source record.'}
              </p>
            </div>

            <div className="grid gap-6 md:grid-cols-2">
              <div className="rounded-2xl border border-[#10243A]/12 bg-white p-5 space-y-2">
                <h3 className="font-heading text-lg font-bold text-[#10243A]">
                  Eligibility Summary
                </h3>
                <ul className="space-y-1.5 text-xs text-[#334155]">
                  {criteria.max_annual_income != null && (
                    <li>Max Annual Income: <strong>₹{Number(criteria.max_annual_income).toLocaleString('en-IN')}</strong></li>
                  )}
                  {(criteria.min_age != null || criteria.max_age != null) && (
                    <li>Age Range: <strong>{criteria.min_age ?? 0} – {criteria.max_age ?? 'any'} years</strong></li>
                  )}
                  {Array.isArray(criteria.categories) && criteria.categories.length > 0 && (
                    <li>Categories: <strong>{criteria.categories.join(', ')}</strong></li>
                  )}
                  {Array.isArray(criteria.genders) && criteria.genders.length > 0 && (
                    <li>Gender: <strong>{criteria.genders.join(', ')}</strong></li>
                  )}
                  {!criteria.max_annual_income && !criteria.min_age && !criteria.max_age && (
                    <li className="text-[#607184]">
                      Specific numeric limits are not structured in the source record. Check the official portal or ask the AI Assistant.
                    </li>
                  )}
                </ul>
              </div>

              <div className="rounded-2xl border border-[#10243A]/12 bg-white p-5 space-y-2">
                <h3 className="font-heading text-lg font-bold text-[#10243A]">
                  Required Documents
                </h3>
                {docs.length > 0 ? (
                  <ul className="space-y-1.5">
                    {docs.map((doc, idx) => {
                      const label = typeof doc === 'string' ? doc : doc?.name || doc?.code;
                      return (
                        <li key={`${label}-${idx}`} className="flex items-center gap-2 text-xs text-[#334155]">
                          <CheckCircle2 className="h-4 w-4 text-[#176B52] shrink-0" />
                          <span>{label}</span>
                        </li>
                      );
                    })}
                  </ul>
                ) : (
                  <p className="text-xs text-[#607184]">
                    Required document list is not structured in this record. Verify on the official government portal.
                  </p>
                )}
              </div>
            </div>

            {missingFields.length > 0 && (
              <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900">
                <strong>Incomplete source fields:</strong> {missingFields.join(', ')}. Verify directly on the official portal.
              </div>
            )}

            <div className="flex flex-wrap gap-3 pt-2 border-t border-[#10243A]/10">
              <Link
                to={`/schemes/${encodeURIComponent(scheme.id)}/prepare`}
                className="inline-flex items-center gap-2 rounded-full bg-[#10243A] px-5 py-2.5 text-xs font-semibold text-white hover:bg-[#245B9B]"
              >
                <ClipboardList className="h-4 w-4" /> Open Application Preparation Workspace
              </Link>
              <Link
                to="/forms"
                className="inline-flex items-center gap-2 rounded-full bg-[#176B52] px-5 py-2.5 text-xs font-semibold text-white hover:bg-[#125541]"
              >
                <FileEdit className="h-4 w-4" /> Form Assistant
              </Link>
              <Link
                to={`/compare?ids=${encodeURIComponent(scheme.slug || scheme.id)}`}
                className="inline-flex items-center gap-2 rounded-full border border-[#10243A]/20 px-5 py-2.5 text-xs font-semibold text-[#10243A] hover:bg-[#E8F1FA]"
              >
                <GitCompare className="h-4 w-4" /> Compare Scheme
              </Link>
            </div>
          </div>
        </div>
      )}
    </AppLayout>
  );
}
