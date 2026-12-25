import { CheckCircle2, AlertCircle, ArrowRight } from 'lucide-react';
import { Link } from 'react-router-dom';

export default function EligibilityResultCard({ result }) {
  const { scheme, matchScore, eligible, reasons = [], missingCriteria = [] } = result;

  return (
    <div className="rounded-2xl border border-[#B7C5A5] bg-[#F5F2E8] p-5 transition-all duration-300 hover:border-[#405B43]">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="rounded-full bg-[#DCE3C8] px-2.5 py-0.5 text-[11px] font-bold text-[#293F30]">
              {scheme.code}
            </span>
            <span className="text-xs font-medium text-[#405B43]">{scheme.category}</span>
          </div>
          <h3 className="font-heading mt-2 text-xl font-bold text-[#293F30]">{scheme.name}</h3>
          <p className="text-xs text-[#30352F]/70">{scheme.ministry}</p>
        </div>

        <span
          className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-bold ${
            eligible
              ? 'bg-[#405B43] text-[#F5F2E8]'
              : 'border border-[#D8D0BD] bg-[#E8EDDC] text-[#30352F]'
          }`}
        >
          {eligible ? <CheckCircle2 className="h-3.5 w-3.5" /> : <AlertCircle className="h-3.5 w-3.5" />}
          {matchScore}% Match
        </span>
      </div>

      <p className="mt-3 text-sm text-[#30352F]">{scheme.benefitSummary}</p>

      {reasons.length > 0 && (
        <ul className="mt-3 space-y-1">
          {reasons.map((r, i) => (
            <li key={i} className="flex items-start gap-2 text-xs text-[#293F30]">
              <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#405B43]" />
              <span>{r}</span>
            </li>
          ))}
        </ul>
      )}

      {missingCriteria.length > 0 && (
        <ul className="mt-2 space-y-1">
          {missingCriteria.map((m, i) => (
            <li key={i} className="flex items-start gap-2 text-xs text-[#8A4B38]">
              <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
              <span>{m}</span>
            </li>
          ))}
        </ul>
      )}

      <div className="mt-4 flex flex-wrap items-center gap-4 border-t border-[#D8D0BD] pt-3">
        <Link
          to={`/schemes/${scheme.id}`}
          className="text-xs font-semibold text-[#293F30] hover:underline"
        >
          View Details
        </Link>
        <Link
          to={`/checklist?scheme=${scheme.id}`}
          className="text-xs font-semibold text-[#405B43] hover:underline"
        >
          Document Checklist
        </Link>
        <Link
          to={`/apply?scheme=${scheme.id}`}
          className="ml-auto inline-flex items-center gap-1 rounded-full bg-[#405B43] px-3.5 py-1.5 text-xs font-semibold text-[#F5F2E8] hover:bg-[#293F30]"
        >
          Prepare Application <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </div>
    </div>
  );
}
