import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Search, ExternalLink, ArrowRight, Compass } from 'lucide-react';
import AppLayout from '../components/AppLayout';
import { SkeletonList } from '../components/Skeleton';
import EmptyState from '../components/EmptyState';
import { useLanguage } from '../context/LanguageContext';
import { schemeService } from '../services/domainServices';

const CATEGORIES = ['All', 'Agriculture', 'Healthcare', 'Housing', 'Education', 'MSME'];

export default function SchemesPage() {
  const { t } = useLanguage();
  const [schemes, setSchemes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All');
  const [level, setLevel] = useState('All');

  useEffect(() => {
    setLoading(true);
    schemeService
      .getSchemes({ search, category, level })
      .then((res) => setSchemes(res.schemes))
      .finally(() => setLoading(false));
  }, [search, category, level]);

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#10B981]">
              {t.home.schemesEyebrow}
            </p>
            <h1 className="font-display mt-1 text-3xl font-bold text-[#F1F5F9] sm:text-4xl">
              {t.pages.schemesTitle}
            </h1>
            <p className="text-sm text-[#94A3B8]">{t.pages.schemesDesc}</p>
          </div>
          <Link
            to="/compare"
            className="rounded-full border border-white/15 bg-[#121B20] px-5 py-2 text-xs font-semibold text-[#F1F5F9] hover:border-[#10B981]"
          >
            {t.pages.compareSchemes}
          </Link>
        </div>

        <div className="grid gap-3 rounded-2xl border border-white/10 bg-[#121B20] p-4 sm:grid-cols-12">
          <div className="relative sm:col-span-6">
            <Search className="absolute left-3.5 top-3 h-4 w-4 text-[#10B981]" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder={t.pages.searchSchemes}
              className="w-full rounded-full border border-white/15 bg-[#0D1418] pl-10 pr-4 py-2 text-sm text-[#F1F5F9] placeholder:text-[#94A3B8]/50 focus:border-[#10B981] focus:outline-none"
            />
          </div>
          <div className="sm:col-span-3">
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              aria-label="Filter by category"
              className="w-full rounded-full border border-white/15 bg-[#0D1418] px-4 py-2 text-sm text-[#F1F5F9] focus:border-[#10B981] focus:outline-none"
            >
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c === 'All' ? 'All Categories' : c}
                </option>
              ))}
            </select>
          </div>
          <div className="sm:col-span-3">
            <select
              value={level}
              onChange={(e) => setLevel(e.target.value)}
              aria-label="Filter by level"
              className="w-full rounded-full border border-white/15 bg-[#0D1418] px-4 py-2 text-sm text-[#F1F5F9] focus:border-[#10B981] focus:outline-none"
            >
              <option value="All">Central &amp; State</option>
              <option value="Central">Central Govt</option>
              <option value="State">State Govt</option>
            </select>
          </div>
        </div>

        {loading ? (
          <SkeletonList count={4} />
        ) : schemes.length === 0 ? (
          <EmptyState
            icon={Compass}
            title="No schemes matched your filters"
            description="Try clearing your search keyword or switching to All Categories."
          />
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {schemes.map((scheme) => (
              <div
                key={scheme.id}
                className="flex flex-col justify-between rounded-2xl border border-white/10 bg-[#121B20] p-6 transition-all hover:border-[#10B981]/50"
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="rounded-full bg-[#10B981]/15 px-3 py-0.5 text-[11px] font-bold text-[#10B981]">
                      {scheme.level} · {scheme.category}
                    </span>
                    <span className="text-[11px] text-[#94A3B8]">{scheme.ministry}</span>
                  </div>
                  <h2 className="font-heading mt-3 text-xl font-bold text-[#F1F5F9]">
                    {scheme.name}
                  </h2>
                  <p className="mt-2 text-xs leading-relaxed text-[#94A3B8]">
                    {scheme.benefitSummary}
                  </p>
                </div>

                <div className="mt-5 flex items-center justify-between border-t border-white/10 pt-4">
                  <Link
                    to={`/schemes/${scheme.id}`}
                    className="inline-flex items-center gap-1 text-xs font-bold text-[#10B981] hover:underline"
                  >
                    {t.home.viewBrief} <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                  <a
                    href={scheme.officialUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-xs text-[#94A3B8] hover:text-[#F1F5F9]"
                  >
                    .gov.in <ExternalLink className="h-3 w-3" />
                  </a>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
