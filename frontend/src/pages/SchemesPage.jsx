import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Search, ExternalLink, ArrowRight, Compass } from 'lucide-react';
import AppLayout from '../components/AppLayout';
import { SkeletonList } from '../components/Skeleton';
import EmptyState from '../components/EmptyState';
import { schemeService } from '../services/domainServices';

const CATEGORIES = ['All', 'Agriculture', 'Healthcare', 'Housing', 'Education', 'MSME'];

export default function SchemesPage() {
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
            <h1 className="text-2xl font-extrabold text-navy-800">Government Scheme Discovery</h1>
            <p className="text-sm text-slate-600">
              Browse verified Central and State welfare schemes with eligibility and portal links.
            </p>
          </div>
          <Link
            to="/compare"
            className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-bold text-navy-800 hover:bg-slate-50"
          >
            Compare Schemes
          </Link>
        </div>

        <div className="grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 sm:grid-cols-12">
          <div className="relative sm:col-span-6">
            <Search className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search schemes by name, ministry, or keyword..."
              className="w-full rounded-xl border border-slate-300 pl-9 pr-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
            />
          </div>
          <div className="sm:col-span-3">
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              aria-label="Filter by category"
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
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
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-teal-600 focus:outline-none"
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
                className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs hover:shadow-md transition-all"
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="rounded-md bg-navy-800/10 px-2.5 py-0.5 text-xs font-bold text-navy-800">
                      {scheme.code}
                    </span>
                    <span className="rounded-full bg-teal-50 px-2.5 py-0.5 text-[11px] font-semibold text-teal-700">
                      {scheme.level} • {scheme.category}
                    </span>
                  </div>
                  <h2 className="mt-3 text-base font-bold text-slate-900">{scheme.name}</h2>
                  <p className="text-xs text-slate-500">{scheme.ministry}</p>
                  <p className="mt-2.5 text-sm text-slate-700 leading-relaxed">
                    {scheme.benefitSummary}
                  </p>
                </div>

                <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3">
                  <a
                    href={scheme.officialUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-xs font-semibold text-slate-600 hover:text-teal-700"
                  >
                    Official Site <ExternalLink className="h-3 w-3" />
                  </a>
                  <Link
                    to={`/schemes/${scheme.id}`}
                    className="inline-flex items-center gap-1 text-xs font-bold text-navy-800 hover:text-teal-700"
                  >
                    Details &amp; Apply <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
