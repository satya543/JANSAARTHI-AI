import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Search, GitCompare, AlertCircle, Check, Plus, X } from 'lucide-react';
import AppLayout from '../components/AppLayout';
import SchemeComparisonTable from '../components/SchemeComparisonTable';
import { TableLoading } from '../components/Skeleton';
import { schemeService } from '../services/domainServices';

export default function ComparePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [availableSchemes, setAvailableSchemes] = useState([]);
  const [schemeCache, setSchemeCache] = useState({});
  const [search, setSearch] = useState('');
  const [searching, setSearching] = useState(true);
  const [searchError, setSearchError] = useState('');
  const [selectedIds, setSelectedIds] = useState(() => {
    const raw = searchParams.get('ids');
    return raw ? raw.split(',').filter(Boolean).slice(0, 3) : [];
  });
  const [compared, setCompared] = useState([]);
  const [analysis, setAnalysis] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let active = true;
    const timer = window.setTimeout(() => {
      setSearching(true);
      setSearchError('');
      schemeService
        .getSchemes({ search: search.trim() || undefined, page_size: 18 })
        .then((res) => {
          if (!active) return;
          const list = res.items || res.schemes || [];
          setAvailableSchemes(list);
          setSchemeCache((prev) => ({
            ...prev,
            ...Object.fromEntries(list.map((scheme) => [String(scheme.slug || scheme.id), scheme])),
          }));
        })
        .catch((err) => {
          if (!active) return;
          setAvailableSchemes([]);
          setSearchError(err.message || 'Unable to search the live scheme catalogue.');
        })
        .finally(() => { if (active) setSearching(false); });
    }, search.trim() ? 220 : 0);
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [search]);

  useEffect(() => {
    setSearchParams((current) => {
      const existing = current.get('ids') || '';
      const nextIds = selectedIds.join(',');
      if (existing === nextIds) return current;
      const next = new URLSearchParams(current);
      if (nextIds) next.set('ids', nextIds);
      else next.delete('ids');
      return next;
    }, { replace: true });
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
        setSchemeCache((prev) => ({
          ...prev,
          ...Object.fromEntries((res.schemes || res.comparison || []).map((scheme) => [String(scheme.slug || scheme.id), scheme])),
        }));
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
    const normalizedId = String(identifier);
    setSelectedIds((prev) => {
      if (prev.some((item) => String(item) === normalizedId)) return prev.filter((item) => String(item) !== normalizedId);
      if (prev.length >= 3) return prev;
      return [...prev, normalizedId];
    });
  };

  const selectedSchemes = selectedIds.map((id) =>
    schemeCache[String(id)]
      || availableSchemes.find((scheme) => String(scheme.slug || scheme.id) === String(id))
      || compared.find((scheme) => String(scheme.slug || scheme.id) === String(id))
      || { id, slug: id, name: id }
  );

  return (
    <AppLayout>
      <div className="compare-page space-y-6">
        <header className="relative isolate overflow-hidden rounded-[2rem] border border-emerald-100/10 bg-[#0A363B] p-7 text-white shadow-[0_28px_80px_-54px_rgba(0,0,0,.85)] sm:p-9">
          <div className="compare-art pointer-events-none absolute inset-0 -z-10" />
          <p className="inline-flex items-center gap-2 text-[10px] font-bold uppercase tracking-[.22em] text-emerald-200"><GitCompare className="h-4 w-4" /> Evidence led discovery</p>
          <h1 className="mt-2 font-display text-3xl text-white sm:text-4xl">Compare government schemes</h1>
          <p className="mt-2 max-w-2xl text-sm text-emerald-50/70">Search the live catalogue, choose two or three schemes, and review their benefits and eligibility side by side.</p>

          <div className="mt-6 grid gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(280px,.55fr)]">
            <div>
              <label className="relative block">
                <span className="sr-only">Search live schemes</span>
                <Search className="absolute left-4 top-3.5 h-5 w-5 text-emerald-200/75" />
                <input
                  type="search"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search the live scheme catalogue…"
                  className="w-full rounded-2xl border border-emerald-100/20 bg-[#062D32]/70 py-3.5 pl-12 pr-4 text-sm text-white placeholder:text-emerald-50/45 outline-none transition focus:border-emerald-200/70 focus:ring-4 focus:ring-emerald-200/10"
                />
              </label>
              <div className="mt-3 flex items-center justify-between text-[11px] text-emerald-50/60">
                <span>{search.trim() ? `Search results for “${search.trim()}”` : 'Browse the current catalogue'}</span>
                <span>{searching ? 'Searching…' : `${availableSchemes.length} results`}</span>
              </div>
              {searchError && <p className="mt-3 text-xs text-rose-200" role="alert">{searchError}</p>}
              <div className="mt-3 grid gap-2 sm:grid-cols-2">
                {availableSchemes.map((scheme) => {
                  const id = scheme.slug || scheme.id;
                  const active = selectedIds.some((selectedId) => String(selectedId) === String(id));
                  return (
                    <button
                      key={id}
                      type="button"
                      aria-pressed={active}
                      onClick={() => toggleScheme(id)}
                      disabled={!active && selectedIds.length >= 3}
                      className={`group flex min-h-20 items-start gap-3 rounded-2xl border p-3 text-left transition duration-300 disabled:cursor-not-allowed disabled:opacity-40 ${active ? 'border-emerald-200/60 bg-emerald-100/15' : 'border-white/10 bg-white/[0.045] hover:border-emerald-100/30 hover:bg-white/[0.08]'}`}
                    >
                      <span className={`mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-xl ${active ? 'bg-emerald-100 text-[#0A363B]' : 'bg-white/10 text-emerald-100'}`}>{active ? <Check className="h-4 w-4" /> : <Plus className="h-4 w-4" />}</span>
                      <span className="min-w-0">
                        <span className="block line-clamp-2 text-xs font-semibold leading-relaxed text-white">{scheme.name || scheme.code || id}</span>
                        <span className="mt-1 block text-[10px] text-emerald-50/55">{scheme.state || scheme.level || 'Central / State'}{scheme.category ? ` · ${scheme.category}` : ''}</span>
                      </span>
                    </button>
                  );
                })}
                {!searching && availableSchemes.length === 0 && !searchError && <p className="col-span-2 rounded-2xl border border-white/10 bg-white/[0.04] p-5 text-sm text-emerald-50/65">No schemes match this search. Try a shorter name or ministry.</p>}
              </div>
            </div>

            <aside className="rounded-[1.5rem] border border-emerald-100/15 bg-[#062D32]/55 p-4 sm:p-5">
              <div className="flex items-center justify-between gap-3">
                <div><p className="text-[10px] font-bold uppercase tracking-[.2em] text-emerald-200">Comparison set</p><p className="mt-1 text-sm font-semibold text-white">{selectedIds.length} of 3 selected</p></div>
                {selectedIds.length > 0 && <button type="button" onClick={() => setSelectedIds([])} className="text-[11px] font-semibold text-emerald-100/65 hover:text-white">Clear all</button>}
              </div>
              <div className="mt-4 space-y-2">
                {selectedSchemes.map((scheme) => {
                  const id = scheme.slug || scheme.id;
                  return <div key={id} className="flex items-center justify-between gap-3 rounded-xl border border-white/10 bg-white/[0.06] px-3 py-2.5"><p className="min-w-0 line-clamp-2 text-xs font-medium text-white">{scheme.name || id}</p><button type="button" onClick={() => toggleScheme(id)} aria-label={`Remove ${scheme.name || id}`} className="shrink-0 rounded-lg p-1.5 text-emerald-100/65 hover:bg-white/10 hover:text-white"><X className="h-4 w-4" /></button></div>;
                })}
                {selectedIds.length === 0 && <p className="rounded-xl border border-dashed border-white/15 p-4 text-xs leading-relaxed text-emerald-50/50">Choose schemes from the live search results. Their comparison appears below.</p>}
              </div>
            </aside>
          </div>
        </header>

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
                setSelectedIds((prev) => prev.filter((item) => String(item) !== String(idOrSlug)))
              }
            />
          </div>
        )}
      </div>
    </AppLayout>
  );
}
