import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import toast from 'react-hot-toast';
import { CheckCircle2 } from 'lucide-react';
import AppLayout from '../components/AppLayout';
import FormField from '../components/FormField';
import EligibilityResultCard from '../components/EligibilityResultCard';
import { eligibilityService } from '../services/domainServices';
import { INDIAN_STATES } from '../services/mockData';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';

const eligibilitySchema = z.object({
  age: z.coerce.number().min(18, 'Minimum age is 18').max(100, 'Enter a valid age'),
  annualIncome: z.coerce.number().min(0, 'Income cannot be negative'),
  state: z.string().min(2),
  category: z.enum(['General', 'OBC', 'SC', 'ST', 'EWS']),
  occupation: z.enum(['Farmer', 'Student', 'MSME', 'Daily Wage', 'Salaried', 'Unemployed']),
});

export default function EligibilityWizardPage() {
  const { user } = useAuth();
  const { t } = useLanguage();
  const [results, setResults] = useState(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(eligibilitySchema),
    defaultValues: {
      age: 35,
      annualIncome: user?.annualIncome || 185000,
      state: user?.state || 'Andhra Pradesh',
      category: user?.category || 'OBC',
      occupation: user?.occupation || 'Farmer',
    },
  });

  const onSubmit = async (data) => {
    try {
      const res = await eligibilityService.evaluate(data);
      setResults(res.eligibleSchemes);
      toast.success('Eligibility assessment completed!');
    } catch (err) {
      toast.error(err.message || 'Evaluation failed');
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div>
          <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#10B981]">
            Rule-Based Matching
          </p>
          <h1 className="font-display mt-1 text-3xl font-bold text-[#F1F5F9] sm:text-4xl">
            {t.pages.eligibilityTitle}
          </h1>
          <p className="text-sm text-[#94A3B8]">{t.pages.eligibilityDesc}</p>
        </div>

        <form
          onSubmit={handleSubmit(onSubmit)}
          className="rounded-3xl border border-white/10 bg-[#121B20] p-6 space-y-5"
        >
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <FormField label="Age (Years)" error={errors.age?.message} required>
              <input
                type="number"
                {...register('age')}
                className="w-full rounded-xl border border-white/15 bg-[#0D1418] px-3.5 py-2.5 text-sm text-[#F1F5F9] focus:border-[#10B981] focus:outline-none"
              />
            </FormField>

            <FormField label="Annual Family Income (INR)" error={errors.annualIncome?.message} required>
              <input
                type="number"
                {...register('annualIncome')}
                className="w-full rounded-xl border border-white/15 bg-[#0D1418] px-3.5 py-2.5 text-sm text-[#F1F5F9] focus:border-[#10B981] focus:outline-none"
              />
            </FormField>

            <FormField label={t.auth.state} error={errors.state?.message} required>
              <select
                {...register('state')}
                className="w-full rounded-xl border border-white/15 bg-[#0D1418] px-3.5 py-2.5 text-sm text-[#F1F5F9] focus:border-[#10B981] focus:outline-none"
              >
                {INDIAN_STATES.map((st) => (
                  <option key={st} value={st}>
                    {st}
                  </option>
                ))}
              </select>
            </FormField>

            <FormField label="Social Category" error={errors.category?.message} required>
              <select
                {...register('category')}
                className="w-full rounded-xl border border-white/15 bg-[#0D1418] px-3.5 py-2.5 text-sm text-[#F1F5F9] focus:border-[#10B981] focus:outline-none"
              >
                {['General', 'OBC', 'SC', 'ST', 'EWS'].map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </FormField>

            <FormField label="Primary Occupation" error={errors.occupation?.message} required>
              <select
                {...register('occupation')}
                className="w-full rounded-xl border border-white/15 bg-[#0D1418] px-3.5 py-2.5 text-sm text-[#F1F5F9] focus:border-[#10B981] focus:outline-none"
              >
                {['Farmer', 'Student', 'MSME', 'Daily Wage', 'Salaried', 'Unemployed'].map((occ) => (
                  <option key={occ} value={occ}>
                    {occ}
                  </option>
                ))}
              </select>
            </FormField>
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="inline-flex items-center gap-2 rounded-full bg-[#10B981] px-7 py-3 text-sm font-bold text-[#070B0E] hover:bg-[#34D399] disabled:opacity-60"
          >
            <CheckCircle2 className="h-4 w-4" />
            {isSubmitting ? 'Evaluating...' : t.pages.evaluateBtn}
          </button>
        </form>

        {results && (
          <div className="space-y-4">
            <h2 className="font-heading text-2xl font-bold text-[#F1F5F9]">
              Assessment Results ({results.length} Schemes Evaluated)
            </h2>
            <div className="grid gap-4 md:grid-cols-2">
              {results.map((item) => (
                <EligibilityResultCard key={item.scheme.id} result={item} />
              ))}
            </div>
          </div>
        )}
      </div>
    </AppLayout>
  );
}
