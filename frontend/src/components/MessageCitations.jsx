import { ExternalLink, BookOpen } from 'lucide-react';
import { Link } from 'react-router-dom';

export default function MessageCitations({ citations = [] }) {
  if (!citations.length) return null;

  return (
    <div className="mt-3 space-y-2 border-t border-[#D8D0BD] pt-2.5">
      <p className="flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-[0.14em] text-[#405B43]">
        <BookOpen className="h-3.5 w-3.5" />
        Verified Sources &amp; Citations
      </p>
      <div className="grid gap-2 sm:grid-cols-2">
        {citations.map((cite, idx) => {
          const isExternal = cite.url?.startsWith('http');
          return (
            <div
              key={idx}
              className="rounded-xl border border-[#B7C5A5] bg-[#E8EDDC]/80 p-2.5 text-xs"
            >
              <div className="flex items-start justify-between gap-2">
                <span className="font-semibold text-[#293F30]">{cite.title}</span>
                {isExternal ? (
                  <a
                    href={cite.url}
                    target="_blank"
                    rel="noreferrer"
                    className="shrink-0 text-[#405B43] hover:text-[#293F30]"
                    aria-label={`Open ${cite.source}`}
                  >
                    <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                ) : (
                  <Link
                    to={cite.url || '/documents/history'}
                    className="shrink-0 font-semibold text-[#405B43] hover:underline"
                  >
                    View
                  </Link>
                )}
              </div>
              <p className="mt-1 text-[11px] text-[#30352F]/80 line-clamp-2">{cite.snippet}</p>
              <span className="mt-1 inline-block text-[10px] font-medium text-[#405B43]/80">
                {cite.source}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
