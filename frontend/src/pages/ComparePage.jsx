import { useEffect, useState } from 'react';
import AppLayout from '../components/AppLayout';
import SchemeComparisonTable from '../components/SchemeComparisonTable';
import { MOCK_SCHEMES } from '../services/mockData';
import { schemeService } from '../services/domainServices';

export default function ComparePage() {
  const [selectedIds, setSelectedIds] = useState(['pm-kisan', 'ayushman-bharat', 'ysr-rythu-bharosa']);
  const [compared, setCompared] = useState([]);

  useEffect(() => {
    if (selectedIds.length) {
      schemeService.compareSchemes(selectedIds).then((res) => setCompared(res.comparison));
    } else {
      setCompared([]);
    }
  }, [selectedIds]);

  const toggleScheme = (id) => {
    setSelectedIds((prev) => {
      if (prev.includes(id)) return prev.filter((item) => item !== id);
      if (prev.length >= 3) return [...prev.slice(1), id];
      return [...prev, id];
    });
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-800">Scheme Comparison</h1>
          <p className="text-sm text-slate-600">
            Select up to 3 Central or State schemes to compare benefits, documents, and timelines.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          {MOCK_SCHEMES.map((s) => {
            const active = selectedIds.includes(s.id);
            return (
              <button
                key={s.id}
                type="button"
                onClick={() => toggleScheme(s.id)}
                className={`rounded-xl px-3.5 py-2 text-xs font-bold transition-colors ${
                  active
                    ? 'bg-navy-800 text-white shadow-xs'
                    : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
                }`}
              >
                {s.code}
              </button>
            );
          })}
        </div>

        <SchemeComparisonTable schemes={compared} />
      </div>
    </AppLayout>
  );
}
