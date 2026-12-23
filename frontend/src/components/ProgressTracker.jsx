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
                <CheckCircle2 className="h-5 w-5 text-[#405B43]" />
              ) : isCurrent ? (
                <CircleDot className="h-5 w-5 text-[#293F30] animate-pulse" />
              ) : (
                <Clock className="h-5 w-5 text-[#B7C5A5]" />
              )}
            </div>
            <div className="flex-1 border-b border-[#D8D0BD] pb-3 last:border-b-0">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p
                  className={`text-sm font-semibold ${
                    isDone ? 'text-[#293F30]' : isCurrent ? 'text-[#405B43]' : 'text-[#30352F]/50'
                  }`}
                >
                  {step.label}
                </p>
                <span className="text-xs text-[#30352F]/70">{step.date}</span>
              </div>
            </div>
          </li>
        );
      })}
    </ol>
  );
}
