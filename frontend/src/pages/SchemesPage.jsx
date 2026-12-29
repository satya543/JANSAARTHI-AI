import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Search, ExternalLink, ArrowRight, Compass, RotateCcw } from 'lucide-react';
import AppLayout from '../components/AppLayout';
import StateSelect from '../components/StateSelect';
import { SkeletonList } from '../components/Skeleton';
import EmptyState from '../components/EmptyState';
import { useLanguage } from '../context/LanguageContext';
import { schemeService } from '../services/domainServices';

const CATEGORIES = ['All', 'Agriculture', 'Healthcare', 'Housing', 'Education', 'MSME', 'Women', 'Social Welfare'];
const BENEFICIARIES = [
  { value: '', label: 'All Beneficiaries' },
  { value: 'student', label: 'Student' },
  { value: 'farmer', label: 'Farmer' },
  { value: 'woman', label: 'Woman' },
  { value: 'senior', label: 'Senior Citizen' },
  { value: 'disability', label: 'Person with Disability' },
  { value: 'entrepreneur', label: 'Entrepreneur' },
];

export default function SchemesPage() {
  const { t } = useLanguage();
  const [schemes, setSchemes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All');
  const [level, setLevel] = useState('All');
  const [stateFilter, setStateFilter] = useState('');
  const [beneficiary, setBeneficiary] = useState('');
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [pages, setPages] = useState(1);

  useEffect(() => {
    let active = true;
    setLoading(true);
    const params = { page, page_size: 12 };
    if (search.trim()) params.search = search.trim();
    if (category !== 'All') params.category = category;
    if (level !== 'All') params.level = level;
    if (stateFilter) params.state = stateFilter;
    if (beneficiary) params.beneficiary = beneficiary;

    schemeService
      .getSchemes(params)
      .then((res) => {
        if (!active) return;
        const list = res.items || res.schemes || [];
        setSchemes(list);
        setTotal(res.total ?? list.length);
        setPages(res.pages ?? 1);
      })
      .catch(() => {
        if (active) {
          setSchemes([]);
          setTotal(0);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [search, category, level, stateFilter, beneficiary, page]);

  const handleReset = () => {
    setSearch('');
    setCategory('All');
    setLevel('All');
    setStateFilter('');
    setBeneficiary('');
    setPage(1);
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4 rounded-3xl border border-[#10243A]/12 bg-white p-6 sm:p-8">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-[#245B9B]">
              {t.home.schemesEyebrow} • {total.toLocaleString()} Matches
            </p>
            <h1 className="font-display mt-1 text-3xl text-[#10243A] sm:text-4xl">
              {t.pages.schemesTitle}
            </h1>
            <p className="text-sm text-[#607184]">{t.pages.schemesDesc}</p>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleReset}
              className="inline-flex items-center gap-1.5 rounded-full border border-[#10243A]/20 px-4 py-2 text-xs font-semibold text-[#10243A] hover:bg-[#E8EEF6]"
            >
              <RotateCcw className="h-3.5 w-3.5" /> Reset
            </button>
            <Link
              to="/compare"
              className="rounded-full bg-[#10243A] px-5 py-2 text-xs font-semibold text-[#F5F9FC] hover:bg-[#1A3656]"
            >
              {t.pages.compareSchemes}
            </Link>
          </div>
        </div>

        {/* Multi-facet Filter Bar */}
        <div className="grid gap-3 rounded-2xl border border-[#10243A]/12 bg-white p-4 sm:grid-cols-2 lg:grid-cols-12">
          <div className="relative lg:col-span-4">
            <Search className="absolute left-3.5 top-3 h-4 w-4 text-[#607184]" />
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder={t.pages.searchSchemes}
              className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] pl-10 pr-4 py-2.5 text-sm text-[#1E293B] focus:border-[#10243A] focus:bg-white focus:outline-none"
            />
          </div>
          <div className="lg:col-span-2">
            <select
              value={category}
              onChange={(e) => {
                setCategory(e.target.value);
                setPage(1);
              }}
              aria-label="Filter by category"
              className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3 py-2.5 text-sm text-[#1E293B] focus:border-[#10243A] focus:outline-none"
            >
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c === 'All' ? 'All Categories' : c}
                </option>
              ))}
            </select>
          </div>
          <div className="lg:col-span-2">
            <select
              value={level}
              onChange={(e) => {
                setLevel(e.target.value);
                setPage(1);
              }}
              aria-label="Filter by level"
              className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3 py-2.5 text-sm text-[#1E293B] focus:border-[#10243A] focus:outline-none"
            >
              <option value="All">Central &amp; State</option>
              <option value="Central">Central Govt</option>
              <option value="State">State Govt</option>
            </select>
          </div>
          <div className="lg:col-span-2">
            <select
              value={beneficiary}
              onChange={(e) => {
                setBeneficiary(e.target.value);
                setPage(1);
              }}
              aria-label="Filter by beneficiary"
              className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3 py-2.5 text-sm text-[#1E293B] focus:border-[#10243A] focus:outline-none"
            >
              {BENEFICIARIES.map((b) => (
                <option key={b.value} value={b.value}>{b.label}</option>
              ))}
            </select>
          </div>
          <div className="lg:col-span-2">
            <StateSelect
              value={stateFilter}
              onChange={(e) => {
                setStateFilter(e.target.value);
                setPage(1);
              }}
              includeAllOption
              allLabel="All States & UTs"
            />
          </div>
        </div>

        {loading ? (
          <SkeletonList count={4} />
        ) : schemes.length === 0 ? (
          <EmptyState
            icon={Compass}
            title="No matching schemes"
            description="Try clearing your search keyword or adjusting state, category, and beneficiary filters."
          />
        ) : (
          <>
            <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
              {schemes.map((scheme) => (
                <article
                  key={scheme.id}
                  className="flex flex-col justify-between rounded-2xl border border-[#10243A]/12 bg-white p-6 hover:border-[#10243A]/35 transition-colors"
                >
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <span className="rounded-full bg-[#E8F1FA] px-3 py-0.5 text-[11px] font-semibold text-[#10243A]">
                        {scheme.level || 'Central'}
                      </span>
                      <span className="font-mono text-[11px] text-[#607184]">
                        {scheme.category || 'Welfare'}
                      </span>
                    </div>
                    <h2 className="mt-3 text-base font-bold text-[#10243A]">{scheme.name}</h2>
                    <p className="mt-2 text-xs leading-relaxed text-[#607184] line-clamp-3">
                      {scheme.benefit_summary || scheme.description || 'View full scheme guidelines for verified details.'}
                    </p>
                  </div>

                  <div className="mt-5 flex items-center justify-between border-t border-[#10243A]/10 pt-3">
                    <Link
                      to={`/schemes/${scheme.slug || scheme.id}`}
                      className="inline-flex items-center gap-1 text-xs font-semibold text-[#10243A] hover:underline"
                    >
                      Details <ArrowRight className="h-3.5 w-3.5" />
                    </Link>
                    {(scheme.official_url || scheme.officialUrl) && (
                      <a
                        href={scheme.official_url || scheme.officialUrl}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-xs font-medium text-[#607184] hover:text-[#10243A]"
                      >
                        Portal <ExternalLink className="h-3 w-3" />
                      </a>
                    )}
                  </div>
                </article>
              ))}
            </div>

            {pages > 1 && (
              <div className="flex items-center justify-center gap-3 pt-2">
                <button
                  type="button"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  className="rounded-full border border-[#10243A]/20 bg-white px-4 py-1.5 text-xs font-semibold text-[#10243A] disabled:opacity-40"
                >
                  Previous
                </button>
                <span className="font-mono text-xs text-[#607184]">
                  Page {page} of {pages}
                </span>
                <button
                  type="button"
                  disabled={page >= pages}
                  onClick={() => setPage((p) => p + 1)}
                  className="rounded-full border border-[#10243A]/20 bg-white px-4 py-1.5 text-xs font-semibold text-[#10243A] disabled:opacity-40"
                >
                  Next
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </AppLayout>
  );
}
