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
  const { language } = useLanguage();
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
    <div className="min-h-screen flex flex-col bg-[#F5F2E8]">
      <Navbar />
      <PageTransition className="flex-1 mx-auto w-full max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid gap-10 lg:grid-cols-12">
          <div className="lg:col-span-4 space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full border border-[#B7C5A5] bg-[#DCE3C8] px-3.5 py-1 text-[11px] font-bold uppercase tracking-[0.18em] text-[#293F30]">
              <Sparkles className="h-3.5 w-3.5 text-[#405B43]" /> Interactive AI Preview
            </div>
            <h1 className="font-display text-4xl uppercase leading-[0.95] text-[#293F30] sm:text-5xl">
              Civic AI Assistant
            </h1>
            <p className="text-sm leading-relaxed text-[#30352F]/85">
              Test our grounded scheme assistant in English, Hindi, or Telugu. Every answer includes
              official <code className="font-mono text-xs">.gov.in</code> citations.
            </p>

            <div className="space-y-2">
              <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-[#405B43]">
                Try a sample question
              </p>
              <div className="space-y-2">
                {SAMPLE_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => handleAsk(q)}
                    className="w-full rounded-2xl border border-[#B7C5A5] bg-[#E8EDDC]/70 p-3.5 text-left text-xs font-medium text-[#293F30] hover:bg-[#DCE3C8] transition-colors"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>

            <div className="rounded-3xl border border-[#B7C5A5] bg-[#293F30] p-6 text-[#F5F2E8]">
              <p className="text-xs font-bold uppercase tracking-wider text-[#B7C5A5]">
                Full Citizen Copilot
              </p>
              <p className="mt-2 text-xs leading-relaxed text-[#DCE3C8]/90">
                Sign in to analyze your own Aadhaar, Income, or Caste certificates and save chat
                history.
              </p>
              <Link
                to="/assistant"
                className="mt-4 inline-flex items-center gap-2 rounded-full bg-[#DCE3C8] px-4 py-2 text-xs font-bold text-[#293F30] hover:bg-[#F5F2E8]"
              >
                Open Full Workspace <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>

          <div className="lg:col-span-8 flex flex-col rounded-[2rem] border border-[#B7C5A5] bg-[#E8EDDC]/55 overflow-hidden shadow-sm min-h-[540px]">
            <div className="flex items-center justify-between border-b border-[#B7C5A5] bg-[#F5F2E8] px-6 py-4">
              <div className="flex items-center gap-2.5">
                <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#405B43] text-[#F5F2E8]">
                  <Bot className="h-4 w-4" />
                </span>
                <div>
                  <p className="text-sm font-bold text-[#293F30]">JANSAARTHI-AI Scheme Guide</p>
                  <p className="text-[11px] text-[#405B43]">Multilingual RAG • Citation-Grounded</p>
                </div>
              </div>
              <span className="inline-flex items-center gap-1 rounded-full bg-[#DCE3C8] px-3 py-1 text-[11px] font-semibold text-[#293F30]">
                <BookOpen className="h-3 w-3" /> Public Preview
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
                        ? 'bg-[#293F30] text-[#F5F2E8]'
                        : 'border border-[#B7C5A5] bg-[#F5F2E8] text-[#30352F]'
                    }`}
                  >
                    <p>{m.content}</p>
                    {m.citations && <MessageCitations citations={m.citations} />}
                  </div>
                </div>
              ))}
              {loading && (
                <div className="inline-flex items-center gap-2 rounded-2xl border border-[#B7C5A5] bg-[#F5F2E8] px-4 py-2.5 text-xs text-[#405B43]">
                  Searching verified scheme knowledge base...
                </div>
              )}
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleAsk();
              }}
              className="flex items-center gap-2.5 border-t border-[#B7C5A5] bg-[#F5F2E8] p-4"
            >
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask about eligibility, documents, or scheme benefits..."
                className="flex-1 rounded-full border border-[#B7C5A5] bg-[#E8EDDC]/50 px-5 py-3 text-sm text-[#293F30] placeholder:text-[#30352F]/50 focus:border-[#405B43] focus:outline-none"
              />
              <button
                type="submit"
                disabled={loading || !input.trim()}
                className="inline-flex items-center gap-1.5 rounded-full bg-[#293F30] px-5 py-3 text-xs font-semibold text-[#F5F2E8] hover:bg-[#405B43] disabled:opacity-50"
              >
                <Send className="h-3.5 w-3.5" /> Ask
              </button>
            </form>
          </div>
        </div>
      </PageTransition>
      <Footer />
    </div>
  );
}
