import { useEffect, useState } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import { ArrowLeft, Bot, Clock3, Plus, ShieldCheck } from 'lucide-react';
import toast from 'react-hot-toast';
import AppLayout from '../components/AppLayout';
import ChatbotInterface from '../components/ChatbotInterface';
import { aiService } from '../services/domainServices';
import { useLanguage } from '../context/LanguageContext';

export default function AssistantPage() {
  const { language } = useLanguage();
  const [searchParams, setSearchParams] = useSearchParams();
  const requestedSessionId = searchParams.get('session_id');
  const [activeConvId, setActiveConvId] = useState(null);
  const [sessionTitle, setSessionTitle] = useState('A new conversation');
  const [loadingSession, setLoadingSession] = useState(false);
  const [messages, setMessages] = useState([
    {
      id: 'welcome',
      role: 'assistant',
      text: 'Namaste! I am JANSAARTHI AI. Ask me about Indian government schemes, required documents, or your uploaded certificates in English, Hindi, or Telugu.',
      timestamp: 'Now',
      citations: [],
    },
  ]);
  const [sending, setSending] = useState(false);

  useEffect(() => {
    let active = true;
    if (!requestedSessionId) {
      setActiveConvId(null);
      setSessionTitle('A new conversation');
      setMessages([{
        id: 'welcome-new',
        role: 'assistant',
        text: 'Namaste! I am JANSAARTHI AI. Ask me about Indian government schemes, required documents, or your uploaded certificates in English, Hindi, or Telugu.',
        timestamp: 'Now',
        citations: [],
      }]);
      setLoadingSession(false);
      return () => { active = false; };
    }

    setLoadingSession(true);
    setActiveConvId(requestedSessionId);
    Promise.all([aiService.getHistory(), aiService.getHistory(requestedSessionId)])
      .then(([history, detail]) => {
        if (!active) return;
        const sessions = history.conversations || history.sessions || [];
        const session = sessions.find((item) => String(item.id) === requestedSessionId);
        setSessionTitle(session?.title || 'Saved conversation');
        setMessages(Array.isArray(detail.messages) ? detail.messages : []);
      })
      .catch((err) => {
        if (!active) return;
        setMessages([]);
        toast.error(err?.message || 'Unable to reopen this conversation');
      })
      .finally(() => {
        if (active) setLoadingSession(false);
      });
    return () => { active = false; };
  }, [requestedSessionId]);

  const handleNewChat = () => {
    setActiveConvId(null);
    setSessionTitle('A new conversation');
    setSearchParams({}, { replace: true });
    setMessages([
      {
        id: 'welcome-new',
        role: 'assistant',
        text: 'Started a new session. How can I help you with your government documents or scheme applications today?',
        timestamp: 'Now',
        citations: [],
      },
    ]);
  };

  const handleSendMessage = async (text) => {
    const userMsg = {
      id: `u-${Date.now()}`,
      role: 'user',
      text,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };
    setMessages((prev) => [...prev, userMsg]);
    setSending(true);
    try {
      const res = await aiService.sendMessage({
        message: text,
        language,
        session_id: activeConvId || undefined,
      });
      const responseSessionId = res.session_id || res.conversationId;
      if (responseSessionId && !activeConvId) {
        setActiveConvId(responseSessionId);
        setSessionTitle(text.slice(0, 60));
        setSearchParams({ session_id: responseSessionId }, { replace: true });
      }
      const botMsg = {
        id: res.assistant_message_id || `a-${Date.now()}`,
        role: 'assistant',
        text: res.reply || res.answer || 'No grounded response returned.',
        citations: res.citations || [],
        suggestions: res.suggestions || [],
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };
      setMessages((prev) => [...prev, botMsg]);
    } catch (err) {
      toast.error(err.message || 'AI Assistant unavailable');
    } finally {
      setSending(false);
    }
  };

  return (
    <AppLayout>
      <div className="assistant-page space-y-5">
        <header className="assistant-masthead relative isolate overflow-hidden rounded-[2rem] border border-emerald-100/10 bg-[#092F34] px-6 py-6 text-white shadow-[0_28px_80px_-48px_rgba(0,0,0,.85)] sm:px-8">
          <div className="assistant-art pointer-events-none absolute inset-0 -z-20" />
          <div className="pointer-events-none absolute inset-0 -z-10 bg-[linear-gradient(90deg,rgba(6,35,39,.97)_0%,rgba(8,45,48,.93)_48%,rgba(8,51,50,.55)_100%)]" />
          <div className="relative flex flex-wrap items-end justify-between gap-5">
            <div className="max-w-3xl">
              <p className="inline-flex items-center gap-2 rounded-full border border-emerald-100/20 bg-emerald-100/10 px-3 py-1 font-mono text-[10px] font-semibold uppercase tracking-[.2em] text-emerald-100">
                <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-emerald-300" />
                Civic intelligence • {language.toUpperCase()}
              </p>
              <h1 className="mt-3 font-display text-3xl text-white sm:text-4xl">AI Scheme &amp; Document Assistant</h1>
              <p className="mt-2 text-sm text-emerald-50/75">Grounded answers, official citations, and multilingual help. Your conversation stays available in Chat History.</p>
            </div>
            <div className="flex flex-wrap gap-2">
              <Link to="/assistant/history" aria-label="Open chat history" className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-white/20">
                <Clock3 className="h-4 w-4" /> Chat history
              </Link>
              <button type="button" onClick={handleNewChat} className="inline-flex items-center gap-2 rounded-full bg-emerald-100 px-4 py-2.5 text-xs font-bold text-[#0A363B] transition hover:bg-white">
                <Plus className="h-4 w-4" /> New chat
              </button>
            </div>
          </div>
        </header>

        <section className="assistant-chat-shell overflow-hidden rounded-[2rem] border border-emerald-100/15 bg-[#0B3A3E] shadow-[0_30px_90px_-55px_rgba(0,0,0,.85)]">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 px-5 py-3.5 sm:px-7">
            <div className="flex min-w-0 items-center gap-3">
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-emerald-100 text-[#0A363B]"><Bot className="h-5 w-5" /></span>
              <div className="min-w-0">
                <p className="truncate text-sm font-bold text-white">{sessionTitle}</p>
                <p className="text-[11px] text-emerald-100/60">Official-source answers • EN / HI / TE</p>
              </div>
            </div>
            <div className="inline-flex items-center gap-1.5 rounded-full border border-emerald-100/10 bg-black/10 px-3 py-1.5 text-[10px] font-semibold uppercase tracking-wider text-emerald-100/75">
              <ShieldCheck className="h-3.5 w-3.5" /> Private workspace
            </div>
          </div>
          {loadingSession ? (
            <div className="flex min-h-[60vh] items-center justify-center text-sm text-emerald-100/70" role="status">Restoring your conversation…</div>
          ) : (
            <ChatbotInterface
              messages={messages}
              onSendMessage={handleSendMessage}
              sending={sending}
            />
          )}
        </section>
        <div className="flex items-center justify-between px-2 text-[11px] text-emerald-50/60">
          <span>AI guidance is informational. Verify requirements on the official portal.</span>
          <Link to="/assistant/history" className="inline-flex items-center gap-1 font-semibold text-emerald-100 hover:text-white"><ArrowLeft className="h-3 w-3" /> Saved chats</Link>
        </div>
      </div>
    </AppLayout>
  );
}
