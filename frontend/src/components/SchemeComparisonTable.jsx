import { ExternalLink, CheckCircle2, AlertTriangle, HelpCircle, X } from 'lucide-react';

function StatusPill({ status }) {
  if (status === 'confirmed') {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-[#E8F1FC] px-2 py-0.5 text-[10px] font-semibold text-[#315995]">
        <CheckCircle2 className="h-3 w-3" /> Confirmed
      </span>
    );
  }
  if (status === 'requires_official_verification') {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-[#E8F1FA] px-2 py-0.5 text-[10px] font-semibold text-[#245B9B]">
        <HelpCircle className="h-3 w-3" /> Verify on Portal
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-semibold text-amber-800">
      <AlertTriangle className="h-3 w-3" /> Not in Source
    </span>
  );
}

function formatEligibility(criteria) {
  if (!criteria || typeof criteria !== 'object') return null;
  const parts = [];
  if (criteria.min_age != null || criteria.max_age != null) {
    parts.push(`Age: ${criteria.min_age ?? 'Any'}–${criteria.max_age ?? 'Any'}`);
  }
  if (criteria.max_annual_income != null) {
    parts.push(`Max Income: ₹${Number(criteria.max_annual_income).toLocaleString('en-IN')}`);
  }
  if (Array.isArray(criteria.genders) && criteria.genders.length) {
    parts.push(`Gender: ${criteria.genders.join(', ')}`);
  }
  if (Array.isArray(criteria.categories) && criteria.categories.length) {
    parts.push(`Category: ${criteria.categories.join(', ')}`);
  }
  if (Array.isArray(criteria.occupations) && criteria.occupations.length) {
    parts.push(`Occupation: ${criteria.occupations.join(', ')}`);
  }
  if (criteria.requires_student) parts.push('Student required');
  if (criteria.requires_farmer) parts.push('Farmer required');
  return parts.length ? parts.join(' • ') : null;
}

function formatDocs(docs) {
  if (!Array.isArray(docs) || docs.length === 0) return null;
  const names = docs
    .map((d) => (typeof d === 'string' ? d : d?.name || d?.code))
    .filter(Boolean);
  return names.length ? names.join(', ') : null;
}

export default function SchemeComparisonTable({ schemes = [], onRemove }) {
  if (!Array.isArray(schemes) || !schemes.length) return null;

  const rows = [
    {
      label: 'Ministry / Dept',
      render: (s) => ({
        status: s?.ministry ? 'confirmed' : 'not_available_in_source',
        text: s?.ministry || 'Not specified in source record',
      }),
    },
    {
      label: 'Level & State',
      render: (s) => {
        const level = s?.level || 'Unspecified';
        const state = s?.state || 'central';
        return {
          status: s?.level || s?.state ? 'confirmed' : 'not_available_in_source',
          text: `${level} (${state})`,
        };
      },
    },
    {
      label: 'Category',
      render: (s) => ({
        status: s?.category ? 'confirmed' : 'not_available_in_source',
        text: s?.category || 'General',
      }),
    },
    {
      label: 'Key Benefits',
      render: (s) => {
        const benefitsList = Array.isArray(s?.benefits) ? s.benefits.filter(Boolean) : [];
        const text = s?.benefit_summary || s?.benefitSummary || (benefitsList.length ? benefitsList.join('; ') : null);
        return {
          status: text ? 'confirmed' : 'not_available_in_source',
          text: text || 'Not available in source record',
        };
      },
    },
    {
      label: 'Eligibility Criteria',
      render: (s) => {
        const text = formatEligibility(s?.eligibility_criteria);
        return {
          status: text ? 'requires_official_verification' : 'not_available_in_source',
          text: text || 'Structured rules not available in source record',
        };
      },
    },
    {
      label: 'Required Docs',
      render: (s) => {
        const text = formatDocs(s?.required_documents || s?.requiredDocuments);
        return {
          status: text ? 'requires_official_verification' : 'not_available_in_source',
          text: text || 'Not specified in source record — verify on official portal',
        };
      },
    },
    {
      label: 'Application Deadline',
      render: (s) => ({
        status: s?.deadline ? 'requires_official_verification' : 'not_available_in_source',
        text: s?.deadline || 'Not specified in source record',
      }),
    },
    {
      label: 'Official Portal',
      render: (s) => {
        const url = s?.official_url || s?.application_url || s?.officialUrl;
        return {
          status: url ? 'confirmed' : 'not_available_in_source',
          url,
          text: url ? null : 'Official URL not available in source record',
        };
      },
    },
  ];

  return (
    <div className="scheme-comparison overflow-x-auto rounded-2xl border border-[#CBD5E1] bg-white shadow-sm">
      <table className="min-w-full divide-y divide-[#CBD5E1] text-left text-sm">
        <thead className="bg-[#10243A] text-[#F5F9FC]">
          <tr>
            <th className="px-4 py-3.5 text-xs font-bold uppercase tracking-wider w-44">
              Criteria
            </th>
            {schemes.map((s) => (
              <th key={s.id} className="px-4 py-3.5 text-sm font-bold min-w-56">
                <div className="flex items-start justify-between gap-2">
                  <span>{s.name}</span>
                  {onRemove && schemes.length > 2 && (
                    <button
                      type="button"
                      onClick={() => onRemove(s.slug || s.id)}
                      className="rounded-full p-1 text-[#B8CDEC] hover:bg-white/10"
                      aria-label={`Remove ${s.name}`}
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-[#CBD5E1]">
          {rows.map((row) => (
            <tr key={row.label} className="group transition-colors">
              <td className="px-4 py-3 text-xs font-bold uppercase tracking-wide text-[#315995] bg-[#E8F1FA]/40 align-top">
                {row.label}
              </td>
              {schemes.map((s) => {
                const cell = row.render(s);
                return (
                  <td key={s.id} className="px-4 py-3 text-xs text-[#1E293B] leading-relaxed align-top space-y-1.5">
                    <div>
                      <StatusPill status={cell.status} />
                    </div>
                    {cell.url ? (
                      <a
                        href={cell.url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 font-semibold text-[#245B9B] hover:underline"
                      >
                        Visit Official Portal <ExternalLink className="h-3.5 w-3.5" />
                      </a>
                    ) : (
                      <p className={cell.status === 'not_available_in_source' ? 'text-[#607184] italic' : 'text-[#1E293B]'}>
                        {cell.text}
                      </p>
                    )}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
