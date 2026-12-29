import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { GraduationCap, Search, ArrowRight, GitCompare, Calendar, Building2 } from 'lucide-react';
import AppLayout from '../components/AppLayout';
import StateSelect from '../components/StateSelect';
import { schemeService } from '../services/domainServices';

const EDUCATION_LEVELS = ['All', 'Pre-Matric', 'Post-Matric', 'Undergraduate', 'Postgraduate', 'PhD / Research'];
const SCHOLARSHIP_CATEGORIES = ['All', 'Merit-Based', 'Need-Based', 'Central', 'State', 'Minority'];

export default function ScholarshipsPage() {
  const [schemes, setSchemes] = useState([]);
  const [search, setSearch] = useState('');
  const [educationLevel, setEducationLevel] = useState('All');
  const [category, setCategory] = useState('All');
  const [stateFilter, setStateFilter] = useState('');
  const [maxIncome, setMaxIncome] = useState('');
  const [compareIds, setCompareIds] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    schemeService
      .getSchemes({
        search: search || 'scholarship',
        state: stateFilter || undefined,
        scholarship_only: true,
      })
      .then((res) => {
        if (!active) return;
        const list = res.items || res.schemes || [];
        setSchemes(list);
      })
      .catch(() => {
        if (active) setSchemes([]);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [search, stateFilter]);

  const filtered = schemes.filter((s) => {
    const text = `${s.name || ''} ${s.category || ''} ${s.benefit_summary || ''} ${s.description || ''}`.toLowerCase();
    if (educationLevel !== 'All' && !text.includes(educationLevel.toLowerCase().split(' ')[0])) {
      return false;
    }
    if (category !== 'All' && !text.includes(category.toLowerCase().split('-')[0])) {
      return false;
    }
    if (maxIncome && s.max_income && Number(s.max_income) > Number(maxIncome)) {
      return false;
    }
    return true;
  });

  const toggleCompare = (id) => {
    setCompareIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : prev.length < 4 ? [...prev, id] : prev
    );
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="rounded-3xl border border-[#10243A]/12 bg-white p-6 sm:p-8 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-[0.16em] text-[#245B9B]">
              <GraduationCap className="h-4 w-4" /> Dedicated Student Discovery
            </span>
            <h1 className="mt-1 font-display text-3xl sm:text-4xl text-[#10243A]">
              Scholarship Discovery &amp; Comparison
            </h1>
            <p className="mt-1 text-sm text-[#607184]">
              Search Central and State scholarships by education level, income threshold, and category.
            </p>
          </div>
          {compareIds.length >= 2 && (
            <Link
              to={`/compare?ids=${compareIds.join(',')}`}
              className="inline-flex items-center gap-2 rounded-full bg-[#10243A] px-5 py-2.5 text-xs font-semibold text-[#F5F9FC]"
            >
              <GitCompare className="h-4 w-4" /> Compare Selected ({compareIds.length})
            </Link>
          )}
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5 rounded-2xl border border-[#10243A]/12 bg-white p-4">
          <div className="lg:col-span-2 relative">
            <Search className="absolute left-3 top-3 h-4 w-4 text-[#607184]" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search scholarships (e.g., Post-Matric, NSP, Merit)..."
              className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] pl-9 pr-3 py-2 text-sm"
            />
          </div>
          <select
            aria-label="Education level"
            value={educationLevel}
            onChange={(e) => setEducationLevel(e.target.value)}
            className="rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3 py-2 text-sm"
          >
            {EDUCATION_LEVELS.map((lvl) => (
              <option key={lvl} value={lvl}>{lvl}</option>
            ))}
          </select>
          <select
            aria-label="Scholarship category"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3 py-2 text-sm"
          >
            {SCHOLARSHIP_CATEGORIES.map((cat) => (
              <option key={cat} value={cat}>{cat}</option>
            ))}
          </select>
          <input
            type="number"
            value={maxIncome}
            onChange={(e) => setMaxIncome(e.target.value)}
            placeholder="Max Family Income (₹)"
            className="rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3 py-2 text-sm"
          />
          <div className="sm:col-span-2 lg:col-span-5">
            <StateSelect
              value={stateFilter}
              onChange={(e) => setStateFilter(e.target.value)}
              includeAllOption
              allLabel="All States & Union Territories"
            />
          </div>
        </div>

        {loading ? (
          <div className="rounded-2xl border border-[#10243A]/12 bg-white p-8 text-center text-sm text-[#607184]">
            Loading verified scholarship records…
          </div>
        ) : filtered.length === 0 ? (
          <div className="rounded-2xl border border-[#10243A]/12 bg-white p-8 text-center text-sm text-[#607184]">
            No matching scholarships found for the selected filters. Try clearing education level or income filters.
          </div>
        ) : (
          <div className="grid gap-5 md:grid-cols-2">
            {filtered.map((item) => (
              <article key={item.id} className="rounded-2xl border border-[#10243A]/12 bg-white p-6 flex flex-col justify-between gap-4">
                <div className="space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <span className="rounded-full bg-[#B8CDEC] px-3 py-1 text-[11px] font-semibold text-[#10243A]">
                      {item.level || 'Central'} • {item.category || 'Scholarship'}
                    </span>
                    <button
                      type="button"
                      onClick={() => toggleCompare(item.id)}
                      className={`text-xs font-semibold px-2.5 py-1 rounded-full border ${
                        compareIds.includes(item.id)
                          ? 'bg-[#10243A] text-white border-[#10243A]'
                          : 'border-[#10243A]/20 text-[#10243A]'
                      }`}
                    >
                      {compareIds.includes(item.id) ? 'Selected' : 'Compare'}
                    </button>
                  </div>
                  <h2 className="text-lg font-bold text-[#10243A]">{item.name}</h2>
                  <p className="text-sm text-[#607184] line-clamp-3">
                    {item.benefit_summary || item.description || 'Check official scheme guidelines for verified benefit details.'}
                  </p>
                </div>

                <div className="space-y-3 border-t border-[#10243A]/10 pt-3 text-xs text-[#607184]">
                  <div className="flex items-center justify-between">
                    <span className="inline-flex items-center gap-1">
                      <Building2 className="h-3.5 w-3.5" /> {item.ministry || 'Official Department'}
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <Calendar className="h-3.5 w-3.5" /> {item.deadline || 'Verify on official portal'}
                    </span>
                  </div>
                  <Link
                    to={`/schemes/${item.slug || item.id}`}
                    className="inline-flex items-center gap-1.5 font-semibold text-[#10243A] hover:text-[#245B9B]"
                  >
                    View Eligibility &amp; Required Documents <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                </div>
              </article>
            ))}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
