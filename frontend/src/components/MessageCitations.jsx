import { BookOpen, ExternalLink } from 'lucide-react';

export default function MessageCitations({ citations = [] }) {
  if (!citations.length) return null;

  return (
    <div className="mt-3 space-y-2 border-t border-white/10 pt-3">
      <p className="flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider text-[#10B981]">
        <BookOpen className="h-3 w-3" /> Verified Sources
      </p>
      <div className="grid gap-2">
        {citations.map((c, idx) => (
          <a
            key={idx}
            href={c.url || '#'}
            target="_blank"
            rel="noreferrer"
            className="flex items-start justify-between gap-2 rounded-xl border border-white/10 bg-[#121B20] p-2.5 text-xs hover:border-[#10B981]/40"
          >
            <div>
              <p className="font-semibold text-[#F1F5F9]">{c.title}</p>
              {c.snippet && <p className="mt-0.5 text-[11px] text-[#94A3B8]">{c.snippet}</p>}
            </div>
            <ExternalLink className="h-3.5 w-3.5 shrink-0 text-[#10B981]" />
          </a>
        ))}
      </div>
    </div>
  );
}
