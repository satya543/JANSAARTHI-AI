import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Search, GitCompare, AlertCircle } from 'lucide-react';
import AppLayout from '../components/AppLayout';
import SchemeComparisonTable from '../components/SchemeComparisonTable';
import { TableLoading } from '../components/Skeleton';
import { schemeService } from '../services/domainServices';

export default function ComparePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [availableSchemes, setAvailableSchemes] = useState([]);
  const [search, setSearch] = useState('');
  const [selectedIds, setSelectedIds] = useState(() => {
    const raw = searchParams.get('ids');
    return raw ? raw.split(',').filter(Boolean).slice(0, 4) : [];
  });
  const [compared, setCompared] = useState([]);
  const [analysis, setAnalysis] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let active = true;
    schemeService
      .getSchemes({ search: search || undefined, page_size: 15 })
      .then((res) => {
        if (!active) return;
        const list = res.items || res.schemes || [];
        setAvailableSchemes(list);
        if (selectedIds.length === 0 && list.length >= 2) {
          setSelectedIds(list.slice(0, 2).map((s) => s.slug || s.id));
        }
      })
      .catch(() => {
        if (active) setAvailableSchemes([]);
      });
    return () => {
      active = false;
    };
  }, [search]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (selectedIds.length > 0) {
      setSearchParams({ ids: selectedIds.join(',') }, { replace: true });
    }
  }, [selectedIds, setSearchParams]);

  useEffect(() => {
    let active = true;
    if (selectedIds.length < 2) {
      setCompared([]);
      setAnalysis(null);
      return undefined;
    }
    setLoading(true);
    setError('');
    schemeService
      .compareSchemes(selectedIds)
      .then((res) => {
        if (!active) return;
        setCompared(res.schemes || res.comparison || []);
        setAnalysis(res.analysis || null);
      })
      .catch((err) => {
        if (!active) return;
        setError(err.message || 'Unable to load comparison data.');
        setCompared([]);
        setAnalysis(null);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [selectedIds]);

  const toggleScheme = (identifier) => {
    setSelectedIds((prev) => {
      if (prev.includes(identifier)) return prev.filter((item) => item !== identifier);
      if (prev.length >= 4) return [...prev.slice(1), identifier];
      return [...prev, identifier];
    });
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="rounded-3xl border border-[#10243A]/12 bg-white p-6 sm:p-8 space-y-4">
          <div>
            <p className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-[0.16em] text-[#245B9B]">
              <GitCompare className="h-3.5 w-3.5" /> Side-by-Side Comparison
            </p>
            <h1 className="font-display mt-1 text-3xl text-[#10243A] sm:text-4xl">
              Compare Government Schemes
            </h1>
            <p className="text-sm text-[#727B73]">
              Select 2 or 3 Central or State schemes from the live database to compare benefits, eligibility, and official portals.
            </p>
          </div>

          <div className="relative max-w-md">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-[#727B73]" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search schemes to compare..."
              className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] pl-9 pr-3 py-2 text-sm"
            />
          </div>

          <div className="flex flex-wrap gap-2">
            {availableSchemes.map((s) => {
              const id = s.slug || s.id;
              const active = selectedIds.includes(id);
              return (
                <button
                  key={id}
                  type="button"
                  onClick={() => toggleScheme(id)}
                  className={`rounded-full px-4 py-2 text-xs font-semibold transition-colors ${
                    active
                      ? 'bg-[#10243A] text-[#F5F9FC]'
                      : 'border border-[#10243A]/20 bg-[#F5F9FC] text-[#10243A] hover:bg-[#E1EBDD]'
                  }`}
                >
                  {s.name?.slice(0, 38) || s.code || id}
                </button>
              );
            })}
          </div>
        </div>

        {error && (
          <div className="flex items-center gap-2 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-800" role="alert">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {selectedIds.length < 2 ? (
          <div className="rounded-2xl border border-[#10243A]/12 bg-white p-8 text-center text-sm text-[#727B73]">
            Select at least 2 schemes above to display the side-by-side comparison table.
          </div>
        ) : loading ? (
          <TableLoading rows={6} />
        ) : (
          <div className="space-y-5">
            {analysis && (
              <div className="rounded-3xl border border-[#10243A]/12 bg-white p-6 space-y-4">
                <h2 className="font-display text-xl text-[#10243A]">Evidence-Backed Comparison Analysis</h2>
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="rounded-2xl bg-[#E6F4EF] p-4 space-y-1.5">
                    <p className="text-xs font-bold uppercase tracking-wider text-[#176B52]">Similarities</p>
                    {analysis.similarities?.length ? (
                      <ul className="list-disc pl-4 text-xs text-[#1E293B] space-y-1">
                        {analysis.similarities.map((item, i) => <li key={i}>{item}</li>)}
                      </ul>
                    ) : (
                      <p className="text-xs text-[#607184]">No shared structured attributes recorded.</p>
                    )}
                  </div>
                  <div className="rounded-2xl bg-[#E8F1FA] p-4 space-y-1.5">
                    <p className="text-xs font-bold uppercase tracking-wider text-[#245B9B]">Key Differences</p>
                    {analysis.differences?.length ? (
                      <ul className="list-disc pl-4 text-xs text-[#1E293B] space-y-1">
                        {analysis.differences.map((item, i) => <li key={i}>{item}</li>)}
                      </ul>
                    ) : (
                      <p className="text-xs text-[#607184]">All compared structured attributes match.</p>
                    )}
                  </div>
                </div>
                {analysis.missing_information && Object.keys(analysis.missing_information).length > 0 && (
                  <div className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
                    <p className="font-bold mb-1">Missing Source Fields (verify on official portal):</p>
                    <ul className="list-disc pl-4 space-y-0.5">
                      {Object.entries(analysis.missing_information).map(([name, fields]) => (
                        <li key={name}><strong>{name}:</strong> {fields.join(', ')}</li>
                      ))}
                    </ul>
                  </div>
                )}
                {analysis.disclaimer && (
                  <p className="text-[11px] text-[#607184]">{analysis.disclaimer}</p>
                )}
              </div>
            )}
            <SchemeComparisonTable
              schemes={compared}
              onRemove={(idOrSlug) =>
                setSelectedIds((prev) => prev.filter((item) => item !== idOrSlug))
              }
            />
          </div>
        )}
      </div>
    </AppLayout>
  );
}
