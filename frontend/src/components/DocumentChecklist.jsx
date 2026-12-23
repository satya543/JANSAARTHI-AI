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
                ? 'border-[#405B43]/50 bg-[#DCE3C8]/55'
                : 'border-[#B7C5A5] bg-[#F5F2E8]'
            }`}
          >
            <button
              type="button"
              onClick={() => onToggle?.(item.id)}
              className="flex items-start gap-3 text-left"
            >
              {isChecked ? (
                <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-[#405B43]" />
              ) : (
                <Circle className="mt-0.5 h-5 w-5 shrink-0 text-[#B7C5A5]" />
              )}
              <div>
                <p className="text-sm font-semibold text-[#293F30]">{item.documentName}</p>
                <p className="text-xs text-[#30352F]/75">{item.description}</p>
              </div>
            </button>
            <div className="flex items-center gap-2 shrink-0">
              <span
                className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                  item.status === 'uploaded'
                    ? 'bg-[#405B43] text-[#F5F2E8]'
                    : 'bg-[#E8EDDC] text-[#293F30]'
                }`}
              >
                {item.status === 'uploaded' ? 'In Vault' : 'Required'}
              </span>
              {item.status !== 'uploaded' && (
                <Link
                  to="/documents/upload"
                  className="inline-flex items-center gap-1 rounded-full border border-[#B7C5A5] bg-white px-3 py-1 text-xs font-semibold text-[#293F30] hover:bg-[#DCE3C8]"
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
