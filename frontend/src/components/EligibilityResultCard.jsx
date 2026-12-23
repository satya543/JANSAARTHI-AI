import { CheckCircle2, AlertCircle, ArrowRight } from 'lucide-react';
import { Link } from 'react-router-dom';

export default function EligibilityResultCard({ result }) {
  const { scheme, matchScore, eligible, reasons = [], missingCriteria = [] } = result;

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs transition-all hover:shadow-md">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="rounded-md bg-navy-800/10 px-2 py-0.5 text-xs font-bold text-navy-800">
              {scheme.code}
            </span>
            <span className="text-xs font-medium text-slate-500">{scheme.category}</span>
          </div>
          <h3 className="mt-1.5 text-base font-bold text-slate-900">{scheme.name}</h3>
          <p className="text-xs text-slate-500">{scheme.ministry}</p>
        </div>

        <div className="text-right">
          <span
            className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-bold ${
              eligible ? 'bg-emerald-50 text-emerald-700' : 'bg-amber-50 text-amber-700'
            }`}
          >
            {eligible ? <CheckCircle2 className="h-3.5 w-3.5" /> : <AlertCircle className="h-3.5 w-3.5" />}
            {matchScore}% Match
          </span>
        </div>
      </div>

      <p className="mt-3 text-sm text-slate-700">{scheme.benefitSummary}</p>

      {reasons.length > 0 && (
        <ul className="mt-3 space-y-1">
          {reasons.map((r, i) => (
            <li key={i} className="flex items-start gap-2 text-xs text-emerald-800">
              <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600" />
              <span>{r}</span>
            </li>
          ))}
        </ul>
      )}

      {missingCriteria.length > 0 && (
        <ul className="mt-2 space-y-1">
          {missingCriteria.map((m, i) => (
            <li key={i} className="flex items-start gap-2 text-xs text-amber-800">
              <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" />
              <span>{m}</span>
            </li>
          ))}
        </ul>
      )}

      <div className="mt-4 flex flex-wrap items-center gap-3 border-t border-slate-100 pt-3">
        <Link
          to={`/schemes/${scheme.id}`}
          className="text-xs font-semibold text-navy-800 hover:underline"
        >
          View Details
        </Link>
        <Link
          to={`/checklist?scheme=${scheme.id}`}
          className="text-xs font-semibold text-teal-700 hover:underline"
        >
          Document Checklist
        </Link>
        <Link
          to={`/apply?scheme=${scheme.id}`}
          className="ml-auto inline-flex items-center gap-1 rounded-lg bg-navy-800 px-3 py-1.5 text-xs font-semibold text-white hover:bg-navy-700"
        >
          Prepare Application <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </div>
    </div>
  );
}
