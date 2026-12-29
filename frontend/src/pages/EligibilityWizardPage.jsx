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
  age: z.preprocess(
    (value) => (value === '' || value == null ? undefined : Number(value)),
    z.number().min(1, 'Enter a valid age').max(120, 'Enter a valid age').optional(),
  ),
  annualIncome: z.preprocess(
    (value) => (value === '' || value == null ? undefined : value),
    z.coerce.number({ required_error: 'Enter annual family income' }).min(0, 'Income cannot be negative'),
  ),
  state: z.string().min(2),
  district: z.string().optional(),
  gender: z.enum(['male', 'female', 'other', 'prefer_not_to_say']).optional(),
  category: z.enum(['', 'General', 'OBC', 'SC', 'ST', 'EWS']).refine((value) => value !== '', 'Select your social category'),
  ruralUrban: z.enum(['', 'rural', 'urban']).optional(),
  occupation: z.string().optional(),
  educationLevel: z.string().optional(),
  landOwnership: z.boolean().optional(),
  landHoldingAcres: z.coerce.number().min(0).optional(),
  ownsHouse: z.boolean().optional(),
  disabilityStatus: z.boolean().optional(),
}).superRefine((data, ctx) => {
  if (data.beneficiary !== 'student' && data.age == null) {
    ctx.addIssue({ code: 'custom', path: ['age'], message: 'Enter a valid age' });
  }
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
  const [dataCompleteness, setDataCompleteness] = useState(null);
  const [apiError, setApiError] = useState('');

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(eligibilitySchema),
    defaultValues: {
      beneficiary: 'general',
      age: user?.age || '',
      annualIncome: user?.annual_income ?? user?.annualIncome ?? '',
      state: user?.state || '',
      district: user?.district || '',
      gender: user?.gender || 'prefer_not_to_say',
      category: user?.category ? normalizeCategory(user.category) : '',
      ruralUrban: '',
      occupation: user?.occupation || '',
      educationLevel: '',
      landOwnership: undefined,
      landHoldingAcres: '',
      ownsHouse: undefined,
      disabilityStatus: undefined,
    },
  });

  const beneficiary = watch('beneficiary');

  const onSubmit = async (data) => {
    setApiError('');
    try {
      const catMap = { General: 'general', OBC: 'obc', SC: 'sc', ST: 'st', EWS: 'ews' };
      const payload = {
        profile_override: {
          ...(data.beneficiary === 'student' ? {} : { age: Number(data.age) }),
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
              code: a.detail_status || a.status,
              category: a.scheme_category || 'Government Scheme',
              ministry: a.scheme_ministry || a.scheme_state || 'Central / State',
              benefitSummary: a.explanation || '',
            },
            status: a.status,
            detailStatus: a.detail_status,
            eligible: a.eligible,
            matchScore: a.detail_status === 'SOURCE_DATA_INCOMPLETE' ? null : Math.round(a.score || 0),
            reasons: a.matched_criteria || [],
            missingCriteria: [...(a.unmet_criteria || []), ...(a.missing_information || [])],
          }));
      setResults(normalized);
      setDataCompleteness(res.data_completeness || null);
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
        <div className="eligibility-hero relative isolate overflow-hidden rounded-[2rem] border border-emerald-100/10 bg-[#0A363B] p-7 text-white shadow-[0_28px_80px_-54px_rgba(0,0,0,.85)] sm:p-9">
          <div className="eligibility-art pointer-events-none absolute inset-0 -z-10" />
          <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-emerald-200">
            Deterministic Rule-Based Matching
          </p>
          <h1 className="font-display mt-1 text-3xl text-white sm:text-4xl">
            {t.pages.eligibilityTitle}
          </h1>
          <p className="mt-1 text-sm text-emerald-50/70">{t.pages.eligibilityDesc}</p>
        </div>

        <form
          onSubmit={handleSubmit(onSubmit)}
          className="eligibility-form rounded-[2rem] border border-emerald-100/10 bg-[#0D4144] p-6 text-white shadow-[0_24px_70px_-52px_rgba(0,0,0,.9)] sm:p-8 space-y-6"
        >
          {/* Dynamic Beneficiary Tabs */}
          <div className="space-y-2">
            <p className="text-xs font-bold uppercase tracking-wider text-emerald-200">
              1. Select Beneficiary Profile
            </p>
            <div className="flex flex-wrap gap-2">
              {Object.entries(BENEFICIARY_LABELS).map(([key, label]) => (
                <label
                  key={key}
                  className={`cursor-pointer rounded-full px-4 py-2 text-xs font-semibold border transition-colors ${
                    beneficiary === key
                      ? 'bg-emerald-100 text-[#0A363B] border-emerald-100'
                      : 'bg-white/[0.06] text-emerald-50 border-white/15 hover:bg-white/10'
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
            {beneficiary !== 'student' && (
              <FormField label="Age (Years)" error={errors.age?.message} required>
                <input
                  type="number"
                  aria-label="Age (Years)"
                  {...register('age')}
                  className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3.5 py-2.5 text-sm text-[#222C28] focus:border-[#10243A] focus:bg-white focus:outline-none"
                />
              </FormField>
            )}

            <FormField label="Annual Family Income (INR)" error={errors.annualIncome?.message} required>
              <input
                type="number"
                aria-label="Annual Family Income (INR)"
                {...register('annualIncome')}
                className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3.5 py-2.5 text-sm text-[#222C28] focus:border-[#10243A] focus:bg-white focus:outline-none"
              />
            </FormField>

            <FormField label={t.auth.state} error={errors.state?.message} required>
              <select
                aria-label="State"
                {...register('state')}
                className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3.5 py-2.5 text-sm text-[#222C28] focus:border-[#10243A] focus:bg-white focus:outline-none"
              >
                <option value="">Select a state</option>
                {INDIAN_STATES.map((st) => (
                  <option key={st} value={st}>{st}</option>
                ))}
              </select>
            </FormField>

            <FormField label="Social Category" error={errors.category?.message} required>
              <select
                aria-label="Social Category"
                {...register('category')}
                className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3.5 py-2.5 text-sm text-[#222C28] focus:border-[#10243A] focus:bg-white focus:outline-none"
              >
                <option value="">Select a social category</option>
                {['General', 'OBC', 'SC', 'ST', 'EWS'].map((cat) => (
                  <option key={cat} value={cat}>{cat}</option>
                ))}
              </select>
            </FormField>

            {beneficiary !== 'woman' && (
              <FormField label="Gender (Optional)">
                <select
                  {...register('gender')}
                  className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3.5 py-2.5 text-sm text-[#222C28] focus:border-[#10243A] focus:bg-white focus:outline-none"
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
                  className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3.5 py-2.5 text-sm text-[#222C28] focus:border-[#10243A] focus:bg-white focus:outline-none"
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
            <div className="grid gap-4 sm:grid-cols-2 rounded-2xl border border-emerald-100/20 bg-[#0A363B] p-4">
              <FormField label="Education Level">
                <select
                  {...register('educationLevel')}
                  className="w-full rounded-xl border border-[#10243A]/20 bg-white px-3.5 py-2.5 text-sm"
                >
                  {['School', 'Intermediate', 'Diploma', 'B.Tech / Engineering', 'Undergraduate', 'Postgraduate', 'PhD'].map((lvl) => (
                    <option key={lvl} value={lvl.toLowerCase()}>{lvl}</option>
                  ))}
                </select>
              </FormField>
              <FormField label="District (Optional)">
                <input
                  type="text"
                  {...register('district')}
                  placeholder="e.g., Krishna"
                  className="w-full rounded-xl border border-[#10243A]/20 bg-white px-3.5 py-2.5 text-sm"
                />
              </FormField>
            </div>
          )}

          {beneficiary === 'farmer' && (
            <div className="grid gap-4 sm:grid-cols-3 items-center rounded-2xl border border-emerald-100/20 bg-[#0A363B] p-4">
              <label className="inline-flex items-center gap-2 text-sm font-medium text-[#10243A] cursor-pointer">
                <input type="checkbox" {...register('landOwnership')} className="accent-[#10243A]" />
                <span>Owns agricultural land</span>
              </label>
              <FormField label="Landholding Size (Acres)">
                <input
                  type="number"
                  step="0.1"
                  {...register('landHoldingAcres')}
                  className="w-full rounded-xl border border-[#10243A]/20 bg-white px-3.5 py-2 text-sm"
                />
              </FormField>
              <FormField label="Location">
                <select
                  {...register('ruralUrban')}
                  className="w-full rounded-xl border border-[#10243A]/20 bg-white px-3.5 py-2 text-sm"
                >
                  <option value="rural">Rural</option>
                  <option value="urban">Urban</option>
                </select>
              </FormField>
            </div>
          )}

          <div className="flex flex-wrap gap-6 text-xs text-emerald-50/85">
            <label className="inline-flex items-center gap-2 cursor-pointer">
              <input type="checkbox" {...register('ownsHouse')} className="accent-[#10243A]" />
              <span>Owns a permanent house</span>
            </label>
            <label className="inline-flex items-center gap-2 cursor-pointer">
              <input type="checkbox" {...register('disabilityStatus')} className="accent-[#10243A]" />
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
            className="inline-flex items-center gap-2 rounded-full bg-emerald-100 px-7 py-3 text-sm font-bold text-[#0A363B] hover:bg-white disabled:opacity-60 transition-colors"
          >
            <CheckCircle2 className="h-4 w-4" />
            {isSubmitting ? 'Evaluating...' : t.pages.evaluateBtn}
          </button>
        </form>

        {results && (
          <div className="space-y-4">
            <h2 className="font-display text-2xl text-white">
              Assessment Results ({results.length} Schemes Evaluated)
            </h2>
            {dataCompleteness && (
              <div className="rounded-2xl border border-[#245B9B]/20 bg-[#E8F1FA] px-4 py-3 text-xs text-[#10243A]">
                <span className="font-bold">Data Completeness Notice:</span> Evaluated {dataCompleteness.evaluated_candidates} candidate schemes
                ({dataCompleteness.with_structured_rules} with structured rules, {dataCompleteness.incomplete_source_records} marked <code>SOURCE_DATA_INCOMPLETE</code>).{' '}
                {dataCompleteness.disclaimer}
              </div>
            )}
            {results.length === 0 ? (
              <div className="rounded-2xl border border-[#10243A]/12 bg-white p-8 text-center text-sm text-[#727B73]">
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
