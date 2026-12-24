import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bot, MessageSquareText, Search, ArrowRight, Clock } from 'lucide-react';
import AppLayout from '../components/AppLayout';
import EmptyState from '../components/EmptyState';
import { aiService } from '../services/domainServices';

export default function ChatHistoryPage() {
  const [sessions, setSessions] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    aiService
      .getHistory()
      .then((res) => setSessions(res.conversations || []))
      .finally(() => setLoading(false));
  }, []);

  const filtered = sessions.filter(
    (s) =>
      s.title?.toLowerCase().includes(search.toLowerCase()) ||
      s.lastMessage?.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#405B43]">
              AI Copilot Archive
            </p>
            <h1 className="font-display text-3xl uppercase text-[#293F30] sm:text-4xl">
              Chat History
            </h1>
          </div>
          <Link
            to="/assistant"
            className="inline-flex items-center gap-2 rounded-full bg-[#293F30] px-5 py-2.5 text-xs font-semibold text-[#F5F2E8] hover:bg-[#405B43]"
          >
            <Bot className="h-4 w-4" /> New AI Session
          </Link>
        </div>

        <div className="relative max-w-md">
          <Search className="absolute left-4 top-3.5 h-4 w-4 text-[#405B43]" />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search past conversations..."
            className="w-full rounded-full border border-[#B7C5A5] bg-[#F5F2E8] pl-10 pr-4 py-2.5 text-sm text-[#293F30] focus:border-[#405B43] focus:outline-none"
          />
        </div>

        {loading ? (
          <div className="grid gap-4 sm:grid-cols-2">
            {[1, 2].map((i) => (
              <div key={i} className="h-32 animate-pulse rounded-3xl bg-[#DCE3C8]/60" />
            ))}
          </div>
        ) : filtered.length === 0 ? (
          <EmptyState
            icon={MessageSquareText}
            title="No saved conversations yet"
            description="Start a conversation with the AI Assistant to save scheme Q&A and document summaries."
            action={
              <Link
                to="/assistant"
                className="inline-flex items-center gap-2 rounded-full bg-[#405B43] px-5 py-2.5 text-xs font-semibold text-[#F5F2E8]"
              >
                Open AI Assistant <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            }
          />
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {filtered.map((session) => (
              <div
                key={session.id}
                className="flex flex-col justify-between rounded-3xl border border-[#B7C5A5] bg-[#F5F2E8] p-6 hover:border-[#293F30] transition-colors"
              >
                <div>
                  <div className="flex items-center justify-between text-[11px] font-semibold text-[#405B43]">
                    <span className="inline-flex items-center gap-1 uppercase tracking-wider">
                      <Clock className="h-3 w-3" /> {session.updatedAt || 'Recent'}
                    </span>
                    <span className="rounded-full bg-[#DCE3C8] px-2.5 py-0.5 text-[#293F30]">
                      {(session.language || 'en').toUpperCase()}
                    </span>
                  </div>
                  <h2 className="font-heading mt-3 text-xl font-bold uppercase text-[#293F30]">
                    {session.title}
                  </h2>
                  <p className="mt-1.5 text-xs leading-relaxed text-[#30352F]/80 line-clamp-2">
                    {session.lastMessage}
                  </p>
                </div>

                <div className="mt-5 flex items-center justify-between border-t border-[#D8D0BD] pt-3">
                  <span className="text-[11px] text-[#30352F]/70">
                    {session.messageCount || 4} messages
                  </span>
                  <Link
                    to="/assistant"
                    className="inline-flex items-center gap-1 text-xs font-bold text-[#293F30] hover:text-[#405B43]"
                  >
                    Resume <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
