import { useEffect, useState } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';
import AppLayout from '../components/AppLayout';
import DocumentChecklist from '../components/DocumentChecklist';
import { SkeletonList } from '../components/Skeleton';
import { eligibilityService, schemeService } from '../services/domainServices';

export default function ChecklistPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [schemes, setSchemes] = useState([]);
  const [schemeId, setSchemeId] = useState(searchParams.get('scheme') || '');
  const [checklist, setChecklist] = useState(null);
  const [checkedIds, setCheckedIds] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    schemeService
      .getSchemes({ page_size: 25 })
      .then((res) => {
        if (!active) return;
        const list = res.items || res.schemes || [];
        setSchemes(list);
        if (!schemeId && list.length > 0) {
          setSchemeId(list[0].id);
        }
      })
      .catch(() => {
        if (active) setSchemes([]);
      });
    return () => {
      active = false;
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!schemeId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    eligibilityService
      .getChecklist(schemeId)
      .then((res) => setChecklist(res))
      .catch(() => setChecklist(null))
      .finally(() => setLoading(false));
  }, [schemeId]);

  const handleSchemeChange = (id) => {
    setSchemeId(id);
    setSearchParams({ scheme: id });
  };

  const toggleItem = (id) => {
    setCheckedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-[#315995]">
              Preparation
            </p>
            <h1 className="font-heading mt-1 text-3xl font-extrabold uppercase text-[#10243A] sm:text-4xl">
              Personalized Document Checklist
            </h1>
            <p className="text-sm text-[#1E293B]/80">
              Automatically cross-checked against your uploaded Citizen Document Vault.
            </p>
          </div>
          <select
            value={schemeId}
            onChange={(e) => handleSchemeChange(e.target.value)}
            aria-label="Select scheme for checklist"
            className="rounded-full border border-[#CBD5E1] bg-[#F5F9FC] px-4 py-2 text-sm font-semibold text-[#10243A] focus:border-[#315995] focus:outline-none"
          >
            {schemes.map((s) => (
              <option key={s.id} value={s.id}>
                {s.code ? `${s.code} — ` : ''}{s.name}
              </option>
            ))}
          </select>
        </div>

        <div className="rounded-2xl border border-[#CBD5E1] bg-[#F5F9FC] p-6 space-y-4">
          {loading ? (
            <SkeletonList count={4} />
          ) : (
            <>
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#CBD5E1] pb-3">
                <h2 className="font-heading text-2xl font-bold text-[#10243A]">
                  {checklist?.schemeName || checklist?.scheme_name || 'Document Checklist'}
                </h2>
                <Link
                  to={`/apply?scheme=${schemeId}`}
                  className="inline-flex items-center gap-1.5 rounded-full bg-[#315995] px-5 py-2 text-xs font-semibold text-[#F5F9FC] hover:bg-[#10243A]"
                >
                  Proceed to Smart Apply <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
              <DocumentChecklist
                items={checklist?.items || []}
                checkedIds={checkedIds}
                onToggle={toggleItem}
              />
            </>
          )}
        </div>
      </div>
    </AppLayout>
  );
}
