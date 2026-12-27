import { MessageSquare, Plus } from 'lucide-react';

export default function ChatHistory({ conversations = [], activeId, onSelect, onNewChat }) {
  return (
    <div className="rounded-2xl border border-[#CBD5E1] bg-[#F5F9FC] p-4">
      <div className="flex items-center justify-between mb-3">
        <h3 className="font-heading text-lg font-bold text-[#10243A]">Chat History</h3>
        <button
          type="button"
          onClick={onNewChat}
          className="inline-flex items-center gap-1 rounded-full bg-[#176B52] px-3 py-1 text-xs font-semibold text-[#F5F9FC] hover:bg-[#10243A] transition-colors"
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
                ? 'bg-[#E6F4EF] text-[#10243A] border border-[#176B52]/40'
                : 'text-[#1E293B] hover:bg-[#E8F1FA]'
            }`}
          >
            <MessageSquare className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#176B52]" />
            <div className="min-w-0">
              <p className="truncate font-semibold">{conv.title}</p>
              <p className="text-[10px] text-[#1E293B]/60">
                {new Date(conv.updatedAt).toLocaleDateString('en-IN')}
              </p>
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}
