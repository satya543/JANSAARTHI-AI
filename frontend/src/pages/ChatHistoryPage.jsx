import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bot, MessageSquareText, Search, ArrowRight, Clock } from 'lucide-react';
import AppLayout from '../components/AppLayout';
import EmptyState from '../components/EmptyState';
import { useLanguage } from '../context/LanguageContext';
import { aiService } from '../services/domainServices';

export default function ChatHistoryPage() {
  const { t } = useLanguage();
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
            <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#10B981]">
              AI Copilot Archive
            </p>
            <h1 className="font-display text-3xl font-bold text-[#F1F5F9] sm:text-4xl">
              {t.pages.chatHistoryTitle}
            </h1>
          </div>
          <Link
            to="/assistant"
            className="inline-flex items-center gap-2 rounded-full bg-[#10B981] px-5 py-2.5 text-xs font-bold text-[#070B0E] hover:bg-[#34D399]"
          >
            <Bot className="h-4 w-4" /> {t.pages.newSession}
          </Link>
        </div>

        <div className="relative max-w-md">
          <Search className="absolute left-4 top-3 h-4 w-4 text-[#10B981]" />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search past conversations..."
            className="w-full rounded-full border border-white/15 bg-[#121B20] pl-10 pr-4 py-2.5 text-sm text-[#F1F5F9] placeholder:text-[#94A3B8]/50 focus:border-[#10B981] focus:outline-none"
          />
        </div>

        {loading ? (
          <div className="grid gap-4 sm:grid-cols-2">
            {[1, 2].map((i) => (
              <div key={i} className="h-32 animate-pulse rounded-3xl bg-[#121B20]" />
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
                className="inline-flex items-center gap-2 rounded-full bg-[#10B981] px-5 py-2.5 text-xs font-bold text-[#070B0E]"
              >
                {t.nav.assistant} <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            }
          />
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {filtered.map((session) => (
              <div
                key={session.id}
                className="flex flex-col justify-between rounded-3xl border border-white/10 bg-[#121B20] p-6 hover:border-[#10B981]/50 transition-colors"
              >
                <div>
                  <div className="flex items-center justify-between text-[11px] font-semibold text-[#10B981]">
                    <span className="inline-flex items-center gap-1 uppercase tracking-wider">
                      <Clock className="h-3 w-3" /> {session.updatedAt || 'Recent'}
                    </span>
                    <span className="rounded-full bg-[#10B981]/15 px-2.5 py-0.5 text-[#10B981]">
                      {(session.language || 'en').toUpperCase()}
                    </span>
                  </div>
                  <h2 className="font-heading mt-3 text-xl font-bold text-[#F1F5F9]">
                    {session.title}
                  </h2>
                  <p className="mt-1.5 text-xs leading-relaxed text-[#94A3B8] line-clamp-2">
                    {session.lastMessage}
                  </p>
                </div>

                <div className="mt-5 flex items-center justify-between border-t border-white/10 pt-3">
                  <span className="text-[11px] text-[#94A3B8]">
                    {session.messageCount || 4} messages
                  </span>
                  <Link
                    to="/assistant"
                    className="inline-flex items-center gap-1 text-xs font-bold text-[#10B981] hover:underline"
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
