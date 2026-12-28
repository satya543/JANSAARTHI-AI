import { BookOpen, ExternalLink } from 'lucide-react';
import { Link } from 'react-router-dom';

export default function MessageCitations({ citations = [] }) {
  const list = Array.isArray(citations) ? citations : [];
  if (!list.length) return null;

  return (
    <div className="mt-3 space-y-2 border-t border-[#CBD5E1]/70 pt-3">
      <p className="flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider text-[#245B9B]">
        <BookOpen className="h-3 w-3" /> Verified Sources ({list.length})
      </p>
      <div className="grid gap-2">
        {list.map((c, idx) => {
          const snippet = c.evidence_snippet || c.snippet || '';
          return (
            <div
              key={idx}
              className="flex items-start justify-between gap-2 rounded-xl border border-[#CBD5E1] bg-white p-2.5 text-xs"
            >
              <div className="min-w-0">
                <p className="font-semibold text-[#10243A]">{c.title || 'Official Source'}</p>
                {snippet && (
                  <p className="mt-0.5 text-[11px] text-[#1E293B]/75 line-clamp-2">{snippet}</p>
                )}
              </div>
              <div className="flex shrink-0 flex-col items-end gap-1.5">
                {c.scheme_url && <Link to={c.scheme_url} className="font-semibold text-[#245B9B] hover:underline">Scheme details</Link>}
                {(c.source_url || c.url) && (
                  <a href={c.source_url || c.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 font-medium text-[#245B9B] hover:underline">
                    Official source <ExternalLink className="h-3 w-3" />
                  </a>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
