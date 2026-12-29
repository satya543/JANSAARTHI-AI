import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Bot,
  MessageSquareText,
  Search,
  ArrowRight,
  Clock,
  Pencil,
  Trash2,
  Check,
  X,
} from 'lucide-react';
import toast from 'react-hot-toast';
import AppLayout from '../components/AppLayout';
import EmptyState from '../components/EmptyState';
import { useLanguage } from '../context/LanguageContext';
import { aiService } from '../services/domainServices';

export default function ChatHistoryPage() {
  const { t } = useLanguage();
  const [sessions, setSessions] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [editingId, setEditingId] = useState(null);
  const [editingTitle, setEditingTitle] = useState('');

  useEffect(() => {
    aiService
      .getHistory()
      .then((res) => setSessions(res.conversations || res.sessions || []))
      .catch(() => setSessions([]))
      .finally(() => setLoading(false));
  }, []);

  const handleStartRename = (session) => {
    setEditingId(session.id);
    setEditingTitle(session.title || '');
  };

  const handleSaveRename = async (sessionId) => {
    const trimmed = editingTitle.trim();
    if (!trimmed) return;
    try {
      await aiService.renameSession(sessionId, trimmed);
      setSessions((prev) =>
        prev.map((s) => (s.id === sessionId ? { ...s, title: trimmed } : s))
      );
      setEditingId(null);
      toast.success('Conversation renamed');
    } catch (err) {
      toast.error(err?.message || 'Unable to rename conversation');
    }
  };

  const handleDelete = async (sessionId) => {
    if (!window.confirm('Delete this conversation and all its messages?')) return;
    try {
      await aiService.deleteSession(sessionId);
      setSessions((prev) => prev.filter((s) => s.id !== sessionId));
      toast.success('Conversation deleted');
    } catch (err) {
      toast.error(err?.message || 'Unable to delete conversation');
    }
  };

  const filtered = sessions.filter(
    (s) =>
      s.title?.toLowerCase().includes(search.toLowerCase()) ||
      s.lastMessage?.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="history-hero relative isolate flex flex-wrap items-center justify-between gap-4 overflow-hidden rounded-[2rem] border border-emerald-100/10 bg-[#0A363B] p-7 text-white shadow-[0_28px_80px_-54px_rgba(0,0,0,.9)] sm:p-9">
          <div className="history-orb pointer-events-none absolute -right-20 -top-28 -z-10 h-80 w-80 rounded-full border border-emerald-100/10" />
          <div>
            <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-emerald-200">
              AI Copilot Archive
            </p>
            <h1 className="font-display text-3xl text-white sm:text-4xl">
              {t.pages.chatHistoryTitle}
            </h1>
          </div>
          <Link
            to="/assistant"
            className="inline-flex items-center gap-2 rounded-full bg-emerald-100 px-5 py-2.5 text-xs font-bold text-[#0A363B] transition hover:bg-white"
          >
            <Bot className="h-4 w-4" /> {t.pages.newSession}
          </Link>
        </div>

        <div className="relative max-w-2xl">
          <Search className="absolute left-4 top-3.5 h-4 w-4 text-emerald-200" />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search past conversations..."
            className="w-full rounded-2xl border border-emerald-100/15 bg-[#0D4144] pl-11 pr-4 py-3 text-sm text-white placeholder:text-emerald-50/45 focus:border-emerald-200/50 focus:outline-none"
          />
        </div>

        {loading ? (
          <div className="grid gap-4 sm:grid-cols-2">
            {[1, 2].map((i) => (
              <div key={i} className="h-36 animate-pulse rounded-3xl bg-emerald-100/10" />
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
                className="inline-flex items-center gap-2 rounded-full bg-[#10243A] px-5 py-2.5 text-xs font-bold text-white"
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
                className="history-card flex flex-col justify-between rounded-3xl border border-emerald-100/10 bg-[#0D4144] p-6 text-white shadow-[0_18px_48px_-40px_rgba(0,0,0,.9)] hover:-translate-y-1 hover:border-emerald-100/25 transition-all duration-500"
              >
                <div>
                  <div className="flex items-center justify-between text-[11px] font-semibold text-emerald-100/70">
                    <span className="inline-flex items-center gap-1 uppercase tracking-wider">
                      <Clock className="h-3 w-3" />{' '}
                      {session.updatedAt ? new Date(session.updatedAt).toLocaleDateString('en-IN') : 'Recent'}
                    </span>
                    <div className="flex items-center gap-1.5">
                      <span className="rounded-full bg-emerald-100/10 px-2.5 py-0.5 text-emerald-100">
                        {(session.language || 'en').toUpperCase()}
                      </span>
                      <button
                        type="button"
                        onClick={() => handleStartRename(session)}
                        aria-label="Rename conversation"
                        className="rounded p-1 text-[#607184] hover:bg-[#E8F1FA] hover:text-[#10243A]"
                      >
                        <Pencil className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDelete(session.id)}
                        aria-label="Delete conversation"
                        className="rounded p-1 text-[#607184] hover:bg-red-50 hover:text-red-700"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>

                  {editingId === session.id ? (
                    <div className="mt-3 flex items-center gap-2">
                      <input
                        type="text"
                        value={editingTitle}
                        onChange={(e) => setEditingTitle(e.target.value)}
                        className="flex-1 rounded-lg border border-[#245B9B] px-2.5 py-1.5 text-sm text-[#10243A] focus:outline-none"
                      />
                      <button
                        type="button"
                        onClick={() => handleSaveRename(session.id)}
                        className="rounded-lg bg-[#176B52] p-1.5 text-white"
                        aria-label="Save title"
                      >
                        <Check className="h-4 w-4" />
                      </button>
                      <button
                        type="button"
                        onClick={() => setEditingId(null)}
                        className="rounded-lg bg-[#E8F1FA] p-1.5 text-[#10243A]"
                        aria-label="Cancel rename"
                      >
                        <X className="h-4 w-4" />
                      </button>
                    </div>
                  ) : (
                    <h2 className="font-heading mt-3 text-lg font-bold text-white">
                      {session.title}
                    </h2>
                  )}

                  <p className="mt-1.5 text-xs leading-relaxed text-emerald-50/60 line-clamp-2">
                    {session.lastMessage || session.messages?.at(-1)?.text || 'Click resume to view full conversation.'}
                  </p>
                </div>

                <div className="mt-5 flex items-center justify-between border-t border-white/10 pt-3">
                  <span className="text-[11px] text-emerald-50/55">
                    {session.messageCount ?? session.messages?.length ?? 0} messages
                  </span>
                  <Link
                    to={`/assistant?session_id=${encodeURIComponent(session.id)}`}
                    className="inline-flex items-center gap-1 text-xs font-bold text-emerald-200 hover:text-white"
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
