import { useState } from 'react';
import { Send, Bot, User } from 'lucide-react';
import MessageCitations from './MessageCitations';
import { useLanguage } from '../context/LanguageContext';

const QUICK_PROMPTS = [
  'Am I eligible for PM-KISAN?',
  'Documents needed for Ayushman Bharat',
  'How to apply for Post-Matric Scholarship?',
];

export default function ChatbotInterface({ messages, onSendMessage, sending }) {
  const [input, setInput] = useState('');
  const { language } = useLanguage();

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!input.trim() || sending) return;
    onSendMessage(input.trim());
    setInput('');
  };

  return (
    <div className="flex h-[560px] flex-col rounded-2xl border border-slate-200 bg-white shadow-2xs overflow-hidden">
      <div className="flex items-center justify-between border-b border-slate-200 bg-navy-800 px-5 py-3.5 text-white">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-teal-600">
            <Bot className="h-4 w-4 text-white" />
          </div>
          <div>
            <h3 className="text-sm font-bold">JANSAARTHI AI Assistant</h3>
            <p className="text-[11px] text-slate-300">
              Multilingual Mode: {language.toUpperCase()} • Grounded in Official Portals
            </p>
          </div>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-slate-50/50">
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            {msg.role === 'assistant' && (
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-teal-600 text-white">
                <Bot className="h-4 w-4" />
              </div>
            )}
            <div
              className={`max-w-[82%] rounded-2xl px-4 py-3 text-sm leading-relaxed shadow-2xs ${
                msg.role === 'user'
                  ? 'bg-navy-800 text-white'
                  : 'bg-white border border-slate-200 text-slate-800'
              }`}
            >
              <p className="whitespace-pre-wrap">{msg.text}</p>
              {msg.role === 'assistant' && <MessageCitations citations={msg.citations} />}
              <span
                className={`mt-1.5 block text-[10px] ${
                  msg.role === 'user' ? 'text-slate-300' : 'text-slate-400'
                }`}
              >
                {msg.timestamp}
              </span>
            </div>
            {msg.role === 'user' && (
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-200 text-navy-800">
                <User className="h-4 w-4" />
              </div>
            )}
          </div>
        ))}
        {sending && (
          <div className="flex items-center gap-2 text-xs text-slate-500 pl-11">
            <span className="h-2 w-2 animate-bounce rounded-full bg-teal-600" />
            <span>Searching official scheme guidelines...</span>
          </div>
        )}
      </div>

      <div className="border-t border-slate-200 bg-white p-3 space-y-2.5">
        <div className="flex flex-wrap gap-1.5">
          {QUICK_PROMPTS.map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => onSendMessage(q)}
              className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-slate-700 hover:border-teal-500 hover:bg-teal-50 transition-colors"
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
            className="flex-1 rounded-xl border border-slate-300 px-4 py-2.5 text-sm focus:border-teal-600 focus:outline-none"
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="inline-flex items-center gap-1.5 rounded-xl bg-teal-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-teal-700 disabled:opacity-50 transition-colors"
          >
            <Send className="h-4 w-4" />
            <span className="hidden sm:inline">Send</span>
          </button>
        </form>
      </div>
    </div>
  );
}
