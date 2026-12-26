import { useEffect, useRef, useState } from 'react';
import { Send, Bot, User, Copy, Check } from 'lucide-react';
import MessageCitations from './MessageCitations';
import SafeMarkdown from './SafeMarkdown';
import { useLanguage } from '../context/LanguageContext';

const QUICK_PROMPTS = [
  'Am I eligible for PM-KISAN?',
  'Documents needed for Ayushman Bharat',
  'How to apply for Post-Matric Scholarship?',
];

export default function ChatbotInterface({ messages, onSendMessage, sending }) {
  const [input, setInput] = useState('');
  const [copiedId, setCopiedId] = useState(null);
  const { language } = useLanguage();
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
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
    <div className="flex h-[560px] flex-col rounded-2xl border border-[#B7C5A5] bg-[#F5F2E8] overflow-hidden">
      <div className="flex items-center justify-between border-b border-[#B7C5A5] bg-[#293F30] px-5 py-3.5 text-[#F5F2E8]">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-[#DCE3C8] text-[#293F30]">
            <Bot className="h-4 w-4" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-[#F5F2E8]">JANSAARTHI AI Assistant</h3>
            <p className="text-[11px] text-[#DCE3C8]/80">
              Multilingual Mode: {language.toUpperCase()} • Grounded in Official Portals
            </p>
          </div>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-[#E8EDDC]/45">
        {(Array.isArray(messages) ? messages : []).map((msg) => (
          <div
            key={msg.id}
            className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            {msg.role === 'assistant' && (
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#405B43] text-[#F5F2E8]">
                <Bot className="h-4 w-4" />
              </div>
            )}
            <div
              className={`max-w-[82%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                msg.role === 'user'
                  ? 'bg-[#405B43] text-[#F5F2E8]'
                  : 'bg-[#F5F2E8] border border-[#B7C5A5] text-[#30352F]'
              }`}
            >
              {msg.role === 'assistant' ? (
                <SafeMarkdown content={msg.text} />
              ) : (
                <p className="whitespace-pre-wrap">{msg.text}</p>
              )}
              {msg.role === 'assistant' && <MessageCitations citations={msg.citations} />}
              <div className="mt-1.5 flex items-center justify-between gap-2">
                <span
                  className={`text-[10px] ${
                    msg.role === 'user' ? 'text-[#DCE3C8]/80' : 'text-[#30352F]/55'
                  }`}
                >
                  {msg.timestamp}
                </span>
                {msg.role === 'assistant' && msg.text && (
                  <button
                    type="button"
                    onClick={() => handleCopy(msg.id, msg.text)}
                    aria-label="Copy response"
                    className="inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] text-[#405B43] hover:bg-[#E8EDDC]"
                  >
                    {copiedId === msg.id ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
                    {copiedId === msg.id ? 'Copied' : 'Copy'}
                  </button>
                )}
              </div>
            </div>
            {msg.role === 'user' && (
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#DCE3C8] text-[#293F30]">
                <User className="h-4 w-4" />
              </div>
            )}
          </div>
        ))}
        {sending && (
          <div className="flex items-center gap-2 text-xs text-[#405B43] pl-11">
            <span className="h-2 w-2 animate-bounce rounded-full bg-[#405B43]" />
            <span>Searching official scheme guidelines...</span>
          </div>
        )}
        <div ref={endRef} />
      </div>

      <div className="border-t border-[#B7C5A5] bg-[#F5F2E8] p-3.5 space-y-2.5">
        <div className="flex flex-wrap gap-1.5">
          {QUICK_PROMPTS.map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => onSendMessage(q)}
              className="rounded-full border border-[#B7C5A5] bg-[#E8EDDC] px-3 py-1 text-xs font-medium text-[#293F30] hover:border-[#405B43] hover:bg-[#DCE3C8] transition-colors"
            >
              {q}
            </button>
          ))}
        </div>
        <form onSubmit={handleSubmit} className="flex gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about schemes, documents, or eligibility in EN / HI / TE..."
            className="flex-1 rounded-full border border-[#B7C5A5] bg-white px-4 py-2.5 text-sm text-[#30352F] focus:border-[#405B43] focus:outline-none"
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="inline-flex items-center gap-1.5 rounded-full bg-[#405B43] px-5 py-2.5 text-sm font-semibold text-[#F5F2E8] hover:bg-[#293F30] disabled:opacity-50 transition-colors"
          >
            <Send className="h-4 w-4" />
            <span className="hidden sm:inline">Send</span>
          </button>
        </form>
      </div>
    </div>
  );
}
