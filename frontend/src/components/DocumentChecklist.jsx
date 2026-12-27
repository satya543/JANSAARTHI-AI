import { CheckCircle2, Circle, Upload } from 'lucide-react';
import { Link } from 'react-router-dom';

export default function DocumentChecklist({ items = [], checkedIds = [], onToggle }) {
  return (
    <div className="space-y-2.5">
      {items.map((item) => {
        const isChecked = checkedIds.includes(item.id) || item.status === 'uploaded';
        return (
          <div
            key={item.id}
            className={`flex items-center justify-between gap-4 rounded-xl border p-4 transition-colors ${
              isChecked
                ? 'border-[#176B52]/50 bg-[#E6F4EF]/55'
                : 'border-[#CBD5E1] bg-[#F5F9FC]'
            }`}
          >
            <button
              type="button"
              onClick={() => onToggle?.(item.id)}
              className="flex items-start gap-3 text-left"
            >
              {isChecked ? (
                <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-[#176B52]" />
              ) : (
                <Circle className="mt-0.5 h-5 w-5 shrink-0 text-[#CBD5E1]" />
              )}
              <div>
                <p className="text-sm font-semibold text-[#10243A]">{item.documentName}</p>
                <p className="text-xs text-[#1E293B]/75">{item.description}</p>
              </div>
            </button>
            <div className="flex items-center gap-2 shrink-0">
              <span
                className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                  item.status === 'uploaded'
                    ? 'bg-[#176B52] text-[#F5F9FC]'
                    : 'bg-[#E8F1FA] text-[#10243A]'
                }`}
              >
                {item.status === 'uploaded' ? 'In Vault' : 'Required'}
              </span>
              {item.status !== 'uploaded' && (
                <Link
                  to="/documents/upload"
                  className="inline-flex items-center gap-1 rounded-full border border-[#CBD5E1] bg-white px-3 py-1 text-xs font-semibold text-[#10243A] hover:bg-[#E6F4EF]"
                >
                  <Upload className="h-3 w-3" /> Upload
                </Link>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
