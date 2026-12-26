import { BookOpen, ExternalLink } from 'lucide-react';

export default function MessageCitations({ citations = [] }) {
  const list = Array.isArray(citations) ? citations : [];
  if (!list.length) return null;

  return (
    <div className="mt-3 space-y-2 border-t border-[#B7C5A5]/70 pt-3">
      <p className="flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider text-[#245B4A]">
        <BookOpen className="h-3 w-3" /> Verified Sources ({list.length})
      </p>
      <div className="grid gap-2">
        {list.map((c, idx) => {
          const href = c.source_url || c.url || '#';
          const snippet = c.evidence_snippet || c.snippet || '';
          const hasValidLink = href && href !== '#';
          return (
            <a
              key={idx}
              href={href}
              target={hasValidLink ? '_blank' : undefined}
              rel={hasValidLink ? 'noreferrer' : undefined}
              className="flex items-start justify-between gap-2 rounded-xl border border-[#B7C5A5] bg-white p-2.5 text-xs hover:border-[#245B4A] transition-colors"
            >
              <div className="min-w-0">
                <p className="font-semibold text-[#173B32]">{c.title || 'Official Source'}</p>
                {snippet && (
                  <p className="mt-0.5 text-[11px] text-[#30352F]/75 line-clamp-2">{snippet}</p>
                )}
              </div>
              {hasValidLink && <ExternalLink className="h-3.5 w-3.5 shrink-0 text-[#245B4A]" />}
            </a>
          );
        })}
      </div>
    </div>
  );
}
