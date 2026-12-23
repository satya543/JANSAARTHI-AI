import { ExternalLink } from 'lucide-react';

export default function SchemeComparisonTable({ schemes = [] }) {
  if (!schemes.length) return null;

  const rows = [
    { label: 'Scheme Code', render: (s) => s.code },
    { label: 'Ministry / Dept', render: (s) => s.ministry },
    { label: 'Level & Coverage', render: (s) => `${s.level} (${s.state})` },
    { label: 'Category', render: (s) => s.category },
    { label: 'Key Benefit', render: (s) => s.benefitSummary },
    { label: 'Avg. Processing', render: (s) => `${s.processingDays} days` },
    { label: 'Required Docs', render: (s) => s.requiredDocuments.join(', ') },
    {
      label: 'Official Portal',
      render: (s) => (
        <a
          href={s.officialUrl}
          target="_blank"
          rel="noreferrer"
          className="inline-flex items-center gap-1 font-semibold text-[#405B43] hover:underline"
        >
          Visit Portal <ExternalLink className="h-3.5 w-3.5" />
        </a>
      ),
    },
  ];

  return (
    <div className="overflow-x-auto rounded-2xl border border-[#B7C5A5] bg-[#F5F2E8]">
      <table className="min-w-full divide-y divide-[#D8D0BD] text-left text-sm">
        <thead className="bg-[#293F30] text-[#F5F2E8]">
          <tr>
            <th className="px-4 py-3.5 text-xs font-bold uppercase tracking-wider w-44">
              Criteria
            </th>
            {schemes.map((s) => (
              <th key={s.id} className="px-4 py-3.5 text-sm font-bold min-w-56">
                {s.name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-[#D8D0BD]">
          {rows.map((row) => (
            <tr key={row.label} className="hover:bg-[#E8EDDC]/50">
              <td className="px-4 py-3 text-xs font-bold uppercase tracking-wide text-[#405B43] bg-[#E8EDDC]/40">
                {row.label}
              </td>
              {schemes.map((s) => (
                <td key={s.id} className="px-4 py-3 text-xs text-[#30352F] leading-relaxed">
                  {row.render(s)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
