import { ExternalLink, BookOpen } from 'lucide-react';
import { Link } from 'react-router-dom';

export default function MessageCitations({ citations = [] }) {
  if (!citations.length) return null;

  return (
    <div className="mt-3 space-y-2 border-t border-slate-200/80 pt-2.5">
      <p className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500">
        <BookOpen className="h-3.5 w-3.5 text-teal-600" />
        Verified Sources &amp; Citations
      </p>
      <div className="grid gap-2 sm:grid-cols-2">
        {citations.map((cite, idx) => {
          const isExternal = cite.url?.startsWith('http');
          return (
            <div
              key={idx}
              className="rounded-xl border border-slate-200 bg-slate-50/90 p-2.5 text-xs"
            >
              <div className="flex items-start justify-between gap-2">
                <span className="font-semibold text-navy-800">{cite.title}</span>
                {isExternal ? (
                  <a
                    href={cite.url}
                    target="_blank"
                    rel="noreferrer"
                    className="shrink-0 text-teal-700 hover:text-teal-800"
                    aria-label={`Open ${cite.source}`}
                  >
                    <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                ) : (
                  <Link
                    to={cite.url || '/documents/history'}
                    className="shrink-0 text-teal-700 hover:underline"
                  >
                    View
                  </Link>
                )}
              </div>
              <p className="mt-1 text-[11px] text-slate-600 line-clamp-2">{cite.snippet}</p>
              <span className="mt-1 inline-block text-[10px] font-medium text-slate-400">
                {cite.source}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
