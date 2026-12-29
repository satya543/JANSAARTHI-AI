import { useEffect, useRef, useState } from 'react';
import { Send, Bot, User, Copy, Check } from 'lucide-react';
import MessageCitations from './MessageCitations';
import SafeMarkdown from './SafeMarkdown';

const QUICK_PROMPTS = [
  'Am I eligible for PM-KISAN?',
  'Documents needed for Ayushman Bharat',
  'How to apply for Post-Matric Scholarship?',
];

export default function ChatbotInterface({ messages, onSendMessage, sending }) {
  const [input, setInput] = useState('');
  const [copiedId, setCopiedId] = useState(null);
  const endRef = useRef(null);

  useEffect(() => {
    if (typeof endRef.current?.scrollIntoView === 'function') {
      endRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, sending]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!input.trim() || sending) return;
    onSendMessage(input.trim());
    setInput('');
  };

  const handleCopy = async (id, text) => {
    try {
      await navigator.clipboard.writeText(text || '');
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 1500);
    } catch {
      // clipboard unavailable
    }
  };

  return (
    <div className="assistant-thread flex h-[calc(100svh-17rem)] min-h-[520px] max-h-[920px] flex-col overflow-hidden bg-[#F4F8FF]">
      <div className="assistant-messages flex-1 space-y-5 overflow-y-auto bg-[radial-gradient(ellipse_at_82%_4%,rgba(191,213,248,.52),transparent_36%),linear-gradient(145deg,#F9FBFF_0%,#EAF1FC_100%)] px-4 py-6 sm:px-8 lg:px-12">
        {(Array.isArray(messages) ? messages : []).map((msg) => (
          <div
            key={msg.id}
            className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            {msg.role === 'assistant' && (
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#315995] text-white">
                <Bot className="h-4 w-4" />
              </div>
            )}
            <div
              className={`max-w-[92%] rounded-[1.4rem] px-5 py-4 text-sm leading-relaxed shadow-[0_14px_35px_-30px_rgba(0,0,0,.8)] sm:max-w-[84%] ${
                msg.role === 'user'
                  ? 'border border-blue-200 bg-[#315995] text-white'
                  : 'border border-[#D5E1F2] bg-white text-[#17243A]'
              }`}
            >
              {msg.role === 'assistant' ? (
                <SafeMarkdown content={msg.text} />
              ) : (
                <p className="whitespace-pre-wrap">{msg.text}</p>
              )}
              {msg.role === 'assistant' && <MessageCitations citations={msg.citations} />}
              {msg.role === 'assistant' && Array.isArray(msg.suggestions) && msg.suggestions.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-1.5 border-t border-[#CBD5E1]/70 pt-3" aria-label="Suggested follow-up questions">
                  {msg.suggestions.slice(0, 4).map((suggestion, index) => (
                    <button
                      key={`${msg.id}-suggestion-${index}`}
                      type="button"
                      disabled={sending}
                      onClick={() => onSendMessage(String(suggestion))}
                      className="rounded-full border border-[#CBD5E1] bg-white px-2.5 py-1 text-[11px] font-medium text-[#10243A] hover:border-[#315995] disabled:opacity-50"
                    >
                      {suggestion}
                    </button>
                  ))}
                </div>
              )}
              <div className="mt-1.5 flex items-center justify-between gap-2">
                <span
                  className={`text-[10px] ${
                    msg.role === 'user' ? 'text-blue-100/90' : 'text-[#607184]'
                  }`}
                >
                  {msg.timestamp}
                </span>
                {msg.role === 'assistant' && msg.text && (
                  <button
                    type="button"
                    onClick={() => handleCopy(msg.id, msg.text)}
                    aria-label="Copy response"
                    className="inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] text-[#315995] hover:bg-[#E8F1FA]"
                  >
                    {copiedId === msg.id ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
                    {copiedId === msg.id ? 'Copied' : 'Copy'}
                  </button>
                )}
              </div>
            </div>
            {msg.role === 'user' && (
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#E8F1FC] text-[#10243A]">
                <User className="h-4 w-4" />
              </div>
            )}
          </div>
        ))}
        {sending && (
          <div className="flex items-center gap-2 pl-11 text-xs text-[#315995]" role="status" aria-live="polite">
            <span className="h-2 w-2 animate-bounce rounded-full bg-blue-500" />
            <span>Checking official scheme sources…</span>
          </div>
        )}
        <div ref={endRef} />
      </div>

      <div className="assistant-composer space-y-3 border-t border-[#D5E1F2] bg-white/95 p-4 sm:px-7 sm:py-5">
        <div className="flex flex-wrap gap-2">
          {QUICK_PROMPTS.map((q) => (
            <button
              key={q}
              type="button"
              disabled={sending}
              onClick={() => onSendMessage(q)}
              className="rounded-full border border-[#CBD9EB] bg-[#F2F6FD] px-3.5 py-2 text-[11px] font-medium text-[#294A7A] transition-colors hover:border-[#7899C5] hover:bg-white disabled:cursor-not-allowed disabled:opacity-60"
            >
              {q}
            </button>
          ))}
        </div>
        <form onSubmit={handleSubmit} className="flex gap-2 rounded-2xl border border-[#C9D8EC] bg-[#F7FAFF] p-1.5 transition-colors focus-within:border-[#547EB6] focus-within:bg-white">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about schemes, documents, or eligibility in EN / HI / TE…"
            aria-label="Message the AI assistant"
            className="min-w-0 flex-1 rounded-xl bg-transparent px-4 py-3 text-sm text-[#17243A] placeholder:text-[#6B7F9C] focus:outline-none"
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="inline-flex items-center gap-2 rounded-xl bg-[#203A66] px-5 py-3 text-sm font-bold text-white transition-colors hover:bg-[#315995] disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            <span className="hidden sm:inline">Send</span>
          </button>
        </form>
      </div>
    </div>
  );
}
