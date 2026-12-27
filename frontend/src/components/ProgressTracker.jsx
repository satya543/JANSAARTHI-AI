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
                <CheckCircle2 className="h-5 w-5 text-[#176B52]" />
              ) : isCurrent ? (
                <CircleDot className="h-5 w-5 text-[#10243A] animate-pulse" />
              ) : (
                <Clock className="h-5 w-5 text-[#CBD5E1]" />
              )}
            </div>
            <div className="flex-1 border-b border-[#CBD5E1] pb-3 last:border-b-0">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p
                  className={`text-sm font-semibold ${
                    isDone ? 'text-[#10243A]' : isCurrent ? 'text-[#176B52]' : 'text-[#1E293B]/50'
                  }`}
                >
                  {step.label}
                </p>
                <span className="text-xs text-[#1E293B]/70">{step.date}</span>
              </div>
            </div>
          </li>
        );
      })}
    </ol>
  );
}
