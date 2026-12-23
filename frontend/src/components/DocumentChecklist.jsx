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
              isChecked ? 'border-emerald-200 bg-emerald-50/40' : 'border-slate-200 bg-white'
            }`}
          >
            <button
              type="button"
              onClick={() => onToggle?.(item.id)}
              className="flex items-start gap-3 text-left"
            >
              {isChecked ? (
                <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600" />
              ) : (
                <Circle className="mt-0.5 h-5 w-5 shrink-0 text-slate-300" />
              )}
              <div>
                <p className="text-sm font-semibold text-slate-900">{item.documentName}</p>
                <p className="text-xs text-slate-500">{item.description}</p>
              </div>
            </button>
            <div className="flex items-center gap-2 shrink-0">
              <span
                className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                  item.status === 'uploaded'
                    ? 'bg-emerald-100 text-emerald-800'
                    : 'bg-amber-100 text-amber-800'
                }`}
              >
                {item.status === 'uploaded' ? 'In Vault' : 'Required'}
              </span>
              {item.status !== 'uploaded' && (
                <Link
                  to="/documents/upload"
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs font-semibold text-navy-800 hover:bg-slate-50"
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
