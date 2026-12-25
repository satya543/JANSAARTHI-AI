import { useEffect, useState } from 'react';
import AppLayout from '../components/AppLayout';
import SchemeComparisonTable from '../components/SchemeComparisonTable';
import { MOCK_SCHEMES } from '../services/mockData';
import { schemeService } from '../services/domainServices';

export default function ComparePage() {
  const [selectedIds, setSelectedIds] = useState([
    'pm-kisan',
    'ayushman-bharat',
    'ysr-rythu-bharosa',
  ]);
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
          <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-[#405B43]">
            Side-by-Side
          </p>
          <h1 className="font-heading mt-1 text-3xl font-extrabold uppercase text-[#293F30] sm:text-4xl">
            Scheme Comparison
          </h1>
          <p className="text-sm text-[#30352F]/80">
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
                className={`rounded-full px-4 py-2 text-xs font-bold transition-colors ${
                  active
                    ? 'bg-[#405B43] text-[#F5F2E8]'
                    : 'border border-[#B7C5A5] bg-[#F5F2E8] text-[#293F30] hover:bg-[#DCE3C8]'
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
