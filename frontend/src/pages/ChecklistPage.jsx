import { useEffect, useState } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';
import AppLayout from '../components/AppLayout';
import DocumentChecklist from '../components/DocumentChecklist';
import { SkeletonList } from '../components/Skeleton';
import { eligibilityService } from '../services/domainServices';
import { MOCK_SCHEMES } from '../services/mockData';

export default function ChecklistPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialScheme = searchParams.get('scheme') || MOCK_SCHEMES[0].id;
  const [schemeId, setSchemeId] = useState(initialScheme);
  const [checklist, setChecklist] = useState(null);
  const [checkedIds, setCheckedIds] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    eligibilityService
      .getChecklist(schemeId)
      .then((res) => setChecklist(res))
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
            <h1 className="text-2xl font-extrabold text-navy-800">Personalized Document Checklist</h1>
            <p className="text-sm text-slate-600">
              Automatically cross-checked against your uploaded Citizen Document Vault.
            </p>
          </div>
          <select
            value={schemeId}
            onChange={(e) => handleSchemeChange(e.target.value)}
            aria-label="Select scheme for checklist"
            className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-800 focus:border-teal-600 focus:outline-none"
          >
            {MOCK_SCHEMES.map((s) => (
              <option key={s.id} value={s.id}>
                {s.code} — {s.name}
              </option>
            ))}
          </select>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-2xs space-y-4">
          {loading ? (
            <SkeletonList count={4} />
          ) : (
            <>
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <h2 className="text-base font-bold text-slate-900">{checklist?.schemeName}</h2>
                <Link
                  to={`/apply?scheme=${schemeId}`}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-navy-800 px-4 py-2 text-xs font-bold text-white hover:bg-navy-700"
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
