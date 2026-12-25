import { MessageSquare, Plus } from 'lucide-react';

export default function ChatHistory({ conversations = [], activeId, onSelect, onNewChat }) {
  return (
    <div className="rounded-2xl border border-[#B7C5A5] bg-[#F5F2E8] p-4">
      <div className="flex items-center justify-between mb-3">
        <h3 className="font-heading text-lg font-bold text-[#293F30]">Chat History</h3>
        <button
          type="button"
          onClick={onNewChat}
          className="inline-flex items-center gap-1 rounded-full bg-[#405B43] px-3 py-1 text-xs font-semibold text-[#F5F2E8] hover:bg-[#293F30] transition-colors"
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
                ? 'bg-[#DCE3C8] text-[#293F30] border border-[#405B43]/40'
                : 'text-[#30352F] hover:bg-[#E8EDDC]'
            }`}
          >
            <MessageSquare className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#405B43]" />
            <div className="min-w-0">
              <p className="truncate font-semibold">{conv.title}</p>
              <p className="text-[10px] text-[#30352F]/60">
                {new Date(conv.updatedAt).toLocaleDateString('en-IN')}
              </p>
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}
