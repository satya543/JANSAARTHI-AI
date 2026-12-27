import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import toast from 'react-hot-toast';
import { CheckCircle2, AlertCircle } from 'lucide-react';
import AppLayout from '../components/AppLayout';
import FormField from '../components/FormField';
import EligibilityResultCard from '../components/EligibilityResultCard';
import { eligibilityService } from '../services/domainServices';
import { INDIAN_STATES } from '../services/mockData';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';

const eligibilitySchema = z.object({
  beneficiary: z.enum(['general', 'student', 'farmer', 'woman', 'senior_citizen']),
  age: z.coerce.number().min(1, 'Enter a valid age').max(120, 'Enter a valid age'),
  annualIncome: z.coerce.number().min(0, 'Income cannot be negative'),
  state: z.string().min(2),
  district: z.string().optional(),
  gender: z.enum(['male', 'female', 'other', 'prefer_not_to_say']).optional(),
  category: z.enum(['General', 'OBC', 'SC', 'ST', 'EWS']),
  ruralUrban: z.enum(['rural', 'urban']).optional(),
  occupation: z.string().min(2).optional(),
  educationLevel: z.string().optional(),
  landOwnership: z.boolean().optional(),
  landHoldingAcres: z.coerce.number().min(0).optional(),
  ownsHouse: z.boolean().optional(),
  disabilityStatus: z.boolean().optional(),
});

const BENEFICIARY_LABELS = {
  general: 'General Citizen',
  student: 'Student',
  farmer: 'Farmer',
  woman: 'Woman',
  senior_citizen: 'Senior Citizen',
};

const CATEGORY_DISPLAY_MAP = {
  general: 'General',
  obc: 'OBC',
  sc: 'SC',
  st: 'ST',
  ews: 'EWS',
};

function normalizeCategory(val) {
  if (!val) return 'OBC';
  return CATEGORY_DISPLAY_MAP[String(val).trim().toLowerCase()] || 'General';
}

export default function EligibilityWizardPage() {
  const { user } = useAuth();
  const { t } = useLanguage();
  const [results, setResults] = useState(null);
  const [apiError, setApiError] = useState('');

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(eligibilitySchema),
    defaultValues: {
      beneficiary: 'farmer',
      age: 35,
      annualIncome: user?.annual_income || user?.annualIncome || 185000,
      state: user?.state || 'Andhra Pradesh',
      district: user?.district || '',
      gender: 'prefer_not_to_say',
      category: normalizeCategory(user?.category),
      ruralUrban: 'rural',
      occupation: user?.occupation || 'Farmer',
      educationLevel: 'undergraduate',
      landOwnership: true,
      landHoldingAcres: 2.5,
      ownsHouse: false,
      disabilityStatus: false,
    },
  });

  const beneficiary = watch('beneficiary');

  const onSubmit = async (data) => {
    setApiError('');
    try {
      const catMap = { General: 'general', OBC: 'obc', SC: 'sc', ST: 'st', EWS: 'ews' };
      const payload = {
        profile_override: {
          age: Number(data.age),
          annual_income: Number(data.annualIncome),
          annual_family_income: Number(data.annualIncome),
          state: data.state,
          district: data.district || null,
          gender: data.beneficiary === 'woman'
            ? 'female'
            : (data.gender && data.gender !== 'prefer_not_to_say' ? data.gender : null),
          category: catMap[data.category] || 'general',
          social_category: catMap[data.category] || 'general',
          occupation: data.occupation,
          education_level: data.beneficiary === 'student' ? data.educationLevel || null : null,
          rural_urban: data.ruralUrban || null,
          is_student: data.beneficiary === 'student',
          is_farmer: data.beneficiary === 'farmer',
          land_ownership: data.beneficiary === 'farmer' ? Boolean(data.landOwnership) : null,
          land_holding_acres: data.beneficiary === 'farmer' ? Number(data.landHoldingAcres || 0) : null,
          owns_house: Boolean(data.ownsHouse),
          disability_status: Boolean(data.disabilityStatus),
          beneficiary_categories: [data.beneficiary],
        },
      };
      const res = await eligibilityService.evaluate(payload);
      // Support both live FastAPI ({ assessments }) and mock ({ eligibleSchemes })
      const normalized = res.eligibleSchemes
        ? res.eligibleSchemes
        : (res.assessments || []).map((a) => ({
            scheme: {
              id: a.scheme_id || a.id,
              slug: a.scheme_slug,
              name: a.scheme_name,
            },
            status: a.status,
            eligible: a.eligible,
            score: a.score,
            matchedCriteria: a.matched_criteria || [],
            unmetCriteria: a.unmet_criteria || [],
            missingInformation: a.missing_information || [],
          }));
      setResults(normalized);
      toast.success('Eligibility assessment completed!');
    } catch (err) {
      const msg = err.message || 'Unable to run eligibility assessment.';
      setApiError(msg);
      toast.error(msg);
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="rounded-3xl border border-[#173B32]/12 bg-white p-6 sm:p-8">
          <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#245B4A]">
            Deterministic Rule-Based Matching
          </p>
          <h1 className="font-display mt-1 text-3xl text-[#173B32] sm:text-4xl">
            {t.pages.eligibilityTitle}
          </h1>
          <p className="mt-1 text-sm text-[#727B73]">{t.pages.eligibilityDesc}</p>
        </div>

        <form
          onSubmit={handleSubmit(onSubmit)}
          className="rounded-3xl border border-[#173B32]/12 bg-white p-6 sm:p-8 space-y-6"
        >
          {/* Dynamic Beneficiary Tabs */}
          <div className="space-y-2">
            <p className="text-xs font-bold uppercase tracking-wider text-[#245B4A]">
              1. Select Beneficiary Profile
            </p>
            <div className="flex flex-wrap gap-2">
              {Object.entries(BENEFICIARY_LABELS).map(([key, label]) => (
                <label
                  key={key}
                  className={`cursor-pointer rounded-full px-4 py-2 text-xs font-semibold border transition-colors ${
                    beneficiary === key
                      ? 'bg-[#173B32] text-[#F8F6EF] border-[#173B32]'
                      : 'bg-[#F8F6EF] text-[#222C28] border-[#173B32]/20 hover:bg-[#E1EBDD]'
                  }`}
                >
                  <input type="radio" value={key} {...register('beneficiary')} className="sr-only" />
                  {label}
                </label>
              ))}
            </div>
          </div>

          {/* Core Citizen Fields */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <FormField label="Age (Years)" error={errors.age?.message} required>
              <input
                type="number"
                {...register('age')}
                className="w-full rounded-xl border border-[#173B32]/20 bg-[#F8F6EF] px-3.5 py-2.5 text-sm text-[#222C28] focus:border-[#173B32] focus:bg-white focus:outline-none"
              />
            </FormField>

            <FormField label="Annual Family Income (INR)" error={errors.annualIncome?.message} required>
              <input
                type="number"
                {...register('annualIncome')}
                className="w-full rounded-xl border border-[#173B32]/20 bg-[#F8F6EF] px-3.5 py-2.5 text-sm text-[#222C28] focus:border-[#173B32] focus:bg-white focus:outline-none"
              />
            </FormField>

            <FormField label={t.auth.state} error={errors.state?.message} required>
              <select
                {...register('state')}
                className="w-full rounded-xl border border-[#173B32]/20 bg-[#F8F6EF] px-3.5 py-2.5 text-sm text-[#222C28] focus:border-[#173B32] focus:bg-white focus:outline-none"
              >
                {INDIAN_STATES.map((st) => (
                  <option key={st} value={st}>{st}</option>
                ))}
              </select>
            </FormField>

            <FormField label="Social Category" error={errors.category?.message} required>
              <select
                {...register('category')}
                className="w-full rounded-xl border border-[#173B32]/20 bg-[#F8F6EF] px-3.5 py-2.5 text-sm text-[#222C28] focus:border-[#173B32] focus:bg-white focus:outline-none"
              >
                {['General', 'OBC', 'SC', 'ST', 'EWS'].map((cat) => (
                  <option key={cat} value={cat}>{cat}</option>
                ))}
              </select>
            </FormField>

            {beneficiary !== 'woman' && (
              <FormField label="Gender (Optional)">
                <select
                  {...register('gender')}
                  className="w-full rounded-xl border border-[#173B32]/20 bg-[#F8F6EF] px-3.5 py-2.5 text-sm text-[#222C28] focus:border-[#173B32] focus:bg-white focus:outline-none"
                >
                  <option value="prefer_not_to_say">Prefer not to disclose</option>
                  <option value="female">Female</option>
                  <option value="male">Male</option>
                  <option value="other">Other</option>
                </select>
              </FormField>
            )}

            {beneficiary !== 'student' && beneficiary !== 'farmer' && (
              <FormField label="Primary Occupation" error={errors.occupation?.message} required>
                <select
                  {...register('occupation')}
                  className="w-full rounded-xl border border-[#173B32]/20 bg-[#F8F6EF] px-3.5 py-2.5 text-sm text-[#222C28] focus:border-[#173B32] focus:bg-white focus:outline-none"
                >
                  {['Farmer', 'Student', 'MSME', 'Daily Wage', 'Salaried', 'Self-Employed', 'Unemployed'].map((occ) => (
                    <option key={occ} value={occ}>{occ}</option>
                  ))}
                </select>
              </FormField>
            )}
          </div>

          {/* Dynamic Contextual Fields */}
          {beneficiary === 'student' && (
            <div className="grid gap-4 sm:grid-cols-2 rounded-2xl border border-[#278567]/25 bg-[#E1EBDD]/40 p-4">
              <FormField label="Education Level">
                <select
                  {...register('educationLevel')}
                  className="w-full rounded-xl border border-[#173B32]/20 bg-white px-3.5 py-2.5 text-sm"
                >
                  {['School', 'Intermediate', 'Diploma', 'Undergraduate', 'Postgraduate', 'PhD'].map((lvl) => (
                    <option key={lvl} value={lvl.toLowerCase()}>{lvl}</option>
                  ))}
                </select>
              </FormField>
              <FormField label="District (Optional)">
                <input
                  type="text"
                  {...register('district')}
                  placeholder="e.g., Krishna"
                  className="w-full rounded-xl border border-[#173B32]/20 bg-white px-3.5 py-2.5 text-sm"
                />
              </FormField>
            </div>
          )}

          {beneficiary === 'farmer' && (
            <div className="grid gap-4 sm:grid-cols-3 items-center rounded-2xl border border-[#278567]/25 bg-[#E1EBDD]/40 p-4">
              <label className="inline-flex items-center gap-2 text-sm font-medium text-[#173B32] cursor-pointer">
                <input type="checkbox" {...register('landOwnership')} className="accent-[#173B32]" />
                <span>Owns agricultural land</span>
              </label>
              <FormField label="Landholding Size (Acres)">
                <input
                  type="number"
                  step="0.1"
                  {...register('landHoldingAcres')}
                  className="w-full rounded-xl border border-[#173B32]/20 bg-white px-3.5 py-2 text-sm"
                />
              </FormField>
              <FormField label="Location">
                <select
                  {...register('ruralUrban')}
                  className="w-full rounded-xl border border-[#173B32]/20 bg-white px-3.5 py-2 text-sm"
                >
                  <option value="rural">Rural</option>
                  <option value="urban">Urban</option>
                </select>
              </FormField>
            </div>
          )}

          <div className="flex flex-wrap gap-6 text-xs text-[#222C28]">
            <label className="inline-flex items-center gap-2 cursor-pointer">
              <input type="checkbox" {...register('ownsHouse')} className="accent-[#173B32]" />
              <span>Owns a permanent house</span>
            </label>
            <label className="inline-flex items-center gap-2 cursor-pointer">
              <input type="checkbox" {...register('disabilityStatus')} className="accent-[#173B32]" />
              <span>Person with disability (PwD)</span>
            </label>
          </div>

          {apiError && (
            <div className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-800" role="alert">
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
              <span>{apiError}</span>
            </div>
          )}

          <button
            type="submit"
            disabled={isSubmitting}
            className="inline-flex items-center gap-2 rounded-full bg-[#173B32] px-7 py-3 text-sm font-semibold text-[#F8F6EF] hover:bg-[#245B4A] disabled:opacity-60 transition-colors"
          >
            <CheckCircle2 className="h-4 w-4" />
            {isSubmitting ? 'Evaluating...' : t.pages.evaluateBtn}
          </button>
        </form>

        {results && (
          <div className="space-y-4">
            <h2 className="font-display text-2xl text-[#173B32]">
              Assessment Results ({results.length} Schemes Evaluated)
            </h2>
            {results.length === 0 ? (
              <div className="rounded-2xl border border-[#173B32]/12 bg-white p-8 text-center text-sm text-[#727B73]">
                No schemes matched the exact criteria. Try adjusting income, state, or beneficiary category.
              </div>
            ) : (
              <div className="grid gap-4 md:grid-cols-2">
                {results.map((item) => (
                  <EligibilityResultCard key={item.scheme.id} result={item} />
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
