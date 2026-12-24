import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Bot, Send, Sparkles, ArrowRight, BookOpen } from 'lucide-react';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import MessageCitations from '../components/MessageCitations';
import { PageTransition } from '../components/animations/MotionPrimitives';
import { useLanguage } from '../context/LanguageContext';
import { aiService } from '../services/domainServices';

const SAMPLE_QUESTIONS = [
  'What documents are required for PM-KISAN registration?',
  'Am I eligible for Ayushman Bharat PM-JAY?',
  'How do I apply for National Scholarship Portal (NSP)?',
  'Tell me about PMAY-G housing subsidy benefits.',
];

export default function PublicAssistantPage() {
  const { language, t } = useLanguage();
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState([
    {
      id: 'pub-welcome',
      role: 'assistant',
      content:
        'Namaste! Ask me any question about Indian Central or State government schemes in English, Hindi, or Telugu. Sign in to connect your uploaded documents for personalized answers.',
      citations: [
        {
          title: 'myScheme Official Portal',
          source: 'Government of India',
          url: 'https://www.myscheme.gov.in/',
          snippet: 'Unified national discovery platform for citizen welfare schemes.',
        },
      ],
    },
  ]);

  const handleAsk = async (text) => {
    const query = (text ?? input).trim();
    if (!query || loading) return;

    setMessages((prev) => [...prev, { id: `u-${Date.now()}`, role: 'user', content: query }]);
    setInput('');
    setLoading(true);
    try {
      const res = await aiService.sendMessage({ message: query, language });
      setMessages((prev) => [
        ...prev,
        { id: `a-${Date.now()}`, role: 'assistant', content: res.reply, citations: res.citations },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#070B0E] text-[#F1F5F9]">
      <Navbar />
      <PageTransition className="flex-1 mx-auto w-full max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid gap-10 lg:grid-cols-12">
          <div className="lg:col-span-4 space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full border border-[#10B981]/35 bg-[#121B20] px-3.5 py-1 text-[11px] font-bold uppercase tracking-[0.18em] text-[#10B981]">
              <Sparkles className="h-3.5 w-3.5" /> Jina v3 + Gemini RAG
            </div>
            <h1 className="font-display text-4xl font-bold leading-[0.98] text-[#F1F5F9] sm:text-5xl">
              {t.pages.publicAiTitle}
            </h1>
            <p className="text-sm leading-relaxed text-[#94A3B8]">{t.pages.publicAiDesc}</p>

            <div className="space-y-2">
              {SAMPLE_QUESTIONS.map((q) => (
                <button
                  key={q}
                  type="button"
                  onClick={() => handleAsk(q)}
                  className="w-full rounded-2xl border border-white/10 bg-[#121B20] p-3.5 text-left text-xs font-medium text-[#F1F5F9] hover:border-[#10B981]/50 transition-colors"
                >
                  {q}
                </button>
              ))}
            </div>

            <div className="rounded-3xl border border-[#10B981]/30 bg-[#0D1418] p-6">
              <p className="text-xs font-bold uppercase tracking-wider text-[#10B981]">
                {t.nav.workspace}
              </p>
              <p className="mt-2 text-xs leading-relaxed text-[#94A3B8]">
                Sign in to analyze your own Aadhaar, Income, or Caste certificates and save chat
                history.
              </p>
              <Link
                to="/assistant"
                className="mt-4 inline-flex items-center gap-2 rounded-full bg-[#10B981] px-4 py-2 text-xs font-bold text-[#070B0E] hover:bg-[#34D399]"
              >
                Open Full Workspace <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>

          <div className="lg:col-span-8 flex flex-col rounded-[2rem] border border-white/10 bg-[#121B20] overflow-hidden shadow-2xl min-h-[540px]">
            <div className="flex items-center justify-between border-b border-white/10 bg-[#0D1418] px-6 py-4">
              <div className="flex items-center gap-2.5">
                <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#10B981]/15 text-[#10B981]">
                  <Bot className="h-4 w-4" />
                </span>
                <div>
                  <p className="text-sm font-bold text-[#F1F5F9]">JANSAARTHI-AI Scheme Guide</p>
                  <p className="text-[11px] text-[#10B981]">Multilingual RAG • Citation-Grounded</p>
                </div>
              </div>
              <span className="inline-flex items-center gap-1 rounded-full border border-white/15 bg-[#121B20] px-3 py-1 text-[11px] font-semibold text-[#94A3B8]">
                <BookOpen className="h-3 w-3 text-[#10B981]" /> Public Preview
              </span>
            </div>

            <div className="flex-1 space-y-4 overflow-y-auto p-6">
              {messages.map((m) => (
                <div
                  key={m.id}
                  className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  <div
                    className={`max-w-xl rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                      m.role === 'user'
                        ? 'bg-[#10B981] text-[#070B0E] font-medium'
                        : 'border border-white/10 bg-[#0D1418] text-[#F1F5F9]'
                    }`}
                  >
                    <p>{m.content}</p>
                    {m.citations && <MessageCitations citations={m.citations} />}
                  </div>
                </div>
              ))}
              {loading && (
                <div className="inline-flex items-center gap-2 rounded-2xl border border-[#10B981]/30 bg-[#0D1418] px-4 py-2.5 text-xs text-[#10B981]">
                  Searching verified scheme knowledge base...
                </div>
              )}
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleAsk();
              }}
              className="flex items-center gap-2.5 border-t border-white/10 bg-[#0D1418] p-4"
            >
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={t.pages.askPlaceholder}
                className="flex-1 rounded-full border border-white/15 bg-[#121B20] px-5 py-3 text-sm text-[#F1F5F9] placeholder:text-[#94A3B8]/50 focus:border-[#10B981] focus:outline-none"
              />
              <button
                type="submit"
                disabled={loading || !input.trim()}
                className="inline-flex items-center gap-1.5 rounded-full bg-[#10B981] px-5 py-3 text-xs font-bold text-[#070B0E] hover:bg-[#34D399] disabled:opacity-50"
              >
                <Send className="h-3.5 w-3.5" /> {t.pages.askBtn}
              </button>
            </form>
          </div>
        </div>
      </PageTransition>
      <Footer />
    </div>
  );
}
