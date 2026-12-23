import { CheckCircle2, Clock, CircleDot } from 'lucide-react';

export default function ProgressTracker({ steps = [] }) {
  return (
    <ol className="space-y-4">
      {steps.map((step, idx) => {
        const isDone = step.status === 'completed';
        const isCurrent = step.status === 'current';
        return (
          <li key={idx} className="flex items-start gap-3">
            <div className="mt-0.5 shrink-0">
              {isDone ? (
                <CheckCircle2 className="h-5 w-5 text-emerald-600" />
              ) : isCurrent ? (
                <CircleDot className="h-5 w-5 text-saffron-600 animate-pulse" />
              ) : (
                <Clock className="h-5 w-5 text-slate-300" />
              )}
            </div>
            <div className="flex-1 border-b border-slate-100 pb-3 last:border-b-0">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p
                  className={`text-sm font-semibold ${
                    isDone ? 'text-slate-900' : isCurrent ? 'text-navy-800' : 'text-slate-400'
                  }`}
                >
                  {step.label}
                </p>
                <span className="text-xs text-slate-500">{step.date}</span>
              </div>
            </div>
          </li>
        );
      })}
    </ol>
  );
}
