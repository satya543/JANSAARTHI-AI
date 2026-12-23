import { MessageSquare, Plus } from 'lucide-react';

export default function ChatHistory({ conversations = [], activeId, onSelect, onNewChat }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-bold text-slate-900">Chat History</h3>
        <button
          type="button"
          onClick={onNewChat}
          className="inline-flex items-center gap-1 rounded-lg bg-navy-800 px-2.5 py-1 text-xs font-semibold text-white hover:bg-navy-700"
        >
          <Plus className="h-3.5 w-3.5" /> New
        </button>
      </div>
      <div className="space-y-1.5">
        {conversations.map((conv) => (
          <button
            key={conv.id}
            type="button"
            onClick={() => onSelect(conv)}
            className={`flex w-full items-start gap-2.5 rounded-xl px-3 py-2.5 text-left text-xs transition-colors ${
              activeId === conv.id
                ? 'bg-teal-50 text-teal-900 border border-teal-200'
                : 'text-slate-600 hover:bg-slate-50'
            }`}
          >
            <MessageSquare className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-600" />
            <div className="min-w-0">
              <p className="truncate font-semibold">{conv.title}</p>
              <p className="text-[10px] text-slate-400">
                {new Date(conv.updatedAt).toLocaleDateString('en-IN')}
              </p>
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}
