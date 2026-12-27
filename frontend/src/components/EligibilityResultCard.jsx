import { CheckCircle2, AlertCircle, ArrowRight } from 'lucide-react';
import { Link } from 'react-router-dom';

export default function EligibilityResultCard({ result }) {
  const { scheme, matchScore, eligible, reasons = [], missingCriteria = [], detailStatus } = result;

  return (
    <div className="rounded-2xl border border-[#CBD5E1] bg-[#F5F9FC] p-5 transition-all duration-300 hover:border-[#176B52]">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="rounded-full bg-[#E6F4EF] px-2.5 py-0.5 text-[11px] font-bold text-[#10243A]">
              {scheme.code}
            </span>
            <span className="text-xs font-medium text-[#176B52]">{scheme.category}</span>
          </div>
          <h3 className="font-heading mt-2 text-xl font-bold text-[#10243A]">{scheme.name}</h3>
          <p className="text-xs text-[#1E293B]/70">{scheme.ministry}</p>
        </div>

        <span
          className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-bold ${
            eligible
              ? 'bg-[#176B52] text-[#F5F9FC]'
              : 'border border-[#CBD5E1] bg-[#E8F1FA] text-[#1E293B]'
          }`}
        >
          {eligible ? <CheckCircle2 className="h-3.5 w-3.5" /> : <AlertCircle className="h-3.5 w-3.5" />}
          {detailStatus === 'SOURCE_DATA_INCOMPLETE' ? 'Rules unavailable' : `${matchScore}% Match`}
        </span>
      </div>

      <p className="mt-3 text-sm text-[#1E293B]">{scheme.benefitSummary}</p>

      {reasons.length > 0 && (
        <ul className="mt-3 space-y-1">
          {reasons.map((r, i) => (
            <li key={i} className="flex items-start gap-2 text-xs text-[#10243A]">
              <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#176B52]" />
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

      <div className="mt-4 flex flex-wrap items-center gap-4 border-t border-[#CBD5E1] pt-3">
        <Link
          to={`/schemes/${scheme.id}`}
          className="text-xs font-semibold text-[#10243A] hover:underline"
        >
          View Scheme &amp; Prepare
        </Link>
        <Link
          to={`/schemes/${scheme.id}/prepare`}
          className="ml-auto inline-flex items-center gap-1 rounded-full bg-[#176B52] px-3.5 py-1.5 text-xs font-semibold text-[#F5F9FC] hover:bg-[#10243A]"
        >
          Application Workspace <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </div>
    </div>
  );
}
