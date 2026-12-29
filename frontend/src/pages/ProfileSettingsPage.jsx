import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import toast from 'react-hot-toast';
import { Save } from 'lucide-react';
import AppLayout from '../components/AppLayout';
import FormField from '../components/FormField';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { INDIAN_STATES } from '../services/mockData';

const profileSchema = z.object({
  fullName: z.string().min(3, 'Full name is required'),
  phone: z.string().min(10, 'Enter valid phone number'),
  state: z.string().min(2),
  district: z.string().min(2, 'District is required'),
  annualIncome: z.coerce.number().int('Enter income in whole rupees').min(0).max(1000000000),
  category: z.enum(['General', 'OBC', 'SC', 'ST', 'EWS']),
  occupation: z.enum(['Farmer', 'Student', 'MSME', 'Daily Wage', 'Salaried', 'Unemployed']),
  preferredLanguage: z.enum(['en', 'hi', 'te']),
});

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

export default function ProfileSettingsPage() {
  const { user, updateUserProfile } = useAuth();
  const { changeLanguage } = useLanguage();

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      fullName: user?.full_name || user?.fullName || '',
      phone: user?.phone || '',
      state: user?.state || 'Andhra Pradesh',
      district: user?.district || 'Guntur',
      annualIncome: user?.annual_income ?? user?.annualIncome ?? 185000,
      category: normalizeCategory(user?.category),
      occupation: user?.occupation || 'Farmer',
      preferredLanguage: user?.preferred_language || user?.preferredLanguage || 'en',
    },
  });

  const onSubmit = async (data) => {
    try {
      await updateUserProfile({
        full_name: data.fullName,
        phone: data.phone,
        state: data.state,
        district: data.district,
        annual_income: Math.trunc(Number(data.annualIncome)),
        category: data.category,
        occupation: data.occupation,
      });
      changeLanguage(data.preferredLanguage);
      toast.success('Profile & language preferences saved!');
    } catch (err) {
      toast.error(err.message || 'Update failed');
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div>
          <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-[#176B52]">
            Account Preferences
          </p>
          <h1 className="font-heading mt-1 text-3xl font-extrabold uppercase text-[#10243A] sm:text-4xl">
            User Profile &amp; Settings
          </h1>
          <p className="text-sm text-[#1E293B]/80">
            Manage your citizen demographic profile and preferred portal language.
          </p>
        </div>

        <form
          onSubmit={handleSubmit(onSubmit)}
          className="rounded-2xl border border-[#CBD5E1] bg-[#F5F9FC] p-6 space-y-5 max-w-3xl"
        >
          <div className="grid gap-4 sm:grid-cols-2">
            <FormField label="Full Name" error={errors.fullName?.message} required>
              <input
                type="text"
                {...register('fullName')}
                className="w-full rounded-xl border border-[#CBD5E1] bg-white px-3.5 py-2.5 text-sm focus:border-[#176B52] focus:outline-none"
              />
            </FormField>

            <FormField label="Mobile Number" error={errors.phone?.message} required>
              <input
                type="tel"
                {...register('phone')}
                className="w-full rounded-xl border border-[#CBD5E1] bg-white px-3.5 py-2.5 text-sm focus:border-[#176B52] focus:outline-none"
              />
            </FormField>

            <FormField label="State / UT" error={errors.state?.message} required>
              <select
                {...register('state')}
                className="w-full rounded-xl border border-[#CBD5E1] bg-white px-3.5 py-2.5 text-sm focus:border-[#176B52] focus:outline-none"
              >
                {INDIAN_STATES.map((st) => (
                  <option key={st} value={st}>
                    {st}
                  </option>
                ))}
              </select>
            </FormField>

            <FormField label="District" error={errors.district?.message} required>
              <input
                type="text"
                {...register('district')}
                className="w-full rounded-xl border border-[#CBD5E1] bg-white px-3.5 py-2.5 text-sm focus:border-[#176B52] focus:outline-none"
              />
            </FormField>

            <FormField label="Annual Family Income (INR)" error={errors.annualIncome?.message}>
              <input
                type="number"
                step="1"
                {...register('annualIncome')}
                className="w-full rounded-xl border border-[#CBD5E1] bg-white px-3.5 py-2.5 text-sm focus:border-[#176B52] focus:outline-none"
              />
            </FormField>

            <FormField label="Social Category" error={errors.category?.message}>
              <select
                {...register('category')}
                className="w-full rounded-xl border border-[#CBD5E1] bg-white px-3.5 py-2.5 text-sm focus:border-[#176B52] focus:outline-none"
              >
                {['General', 'OBC', 'SC', 'ST', 'EWS'].map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </FormField>

            <FormField label="Occupation" error={errors.occupation?.message}>
              <select
                {...register('occupation')}
                className="w-full rounded-xl border border-[#CBD5E1] bg-white px-3.5 py-2.5 text-sm focus:border-[#176B52] focus:outline-none"
              >
                {['Farmer', 'Student', 'MSME', 'Daily Wage', 'Salaried', 'Unemployed'].map((o) => (
                  <option key={o} value={o}>
                    {o}
                  </option>
                ))}
              </select>
            </FormField>

            <FormField label="Portal Language" error={errors.preferredLanguage?.message}>
              <select
                {...register('preferredLanguage')}
                className="w-full rounded-xl border border-[#CBD5E1] bg-white px-3.5 py-2.5 text-sm focus:border-[#176B52] focus:outline-none"
              >
                <option value="en">English</option>
                <option value="hi">हिन्दी (Hindi)</option>
                <option value="te">తెలుగు (Telugu)</option>
              </select>
            </FormField>
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="inline-flex items-center gap-2 rounded-full bg-[#176B52] px-6 py-3 text-sm font-semibold text-[#F5F9FC] hover:bg-[#10243A] disabled:opacity-60"
          >
            <Save className="h-4 w-4" />
            {isSubmitting ? 'Saving...' : 'Save Settings'}
          </button>
        </form>
      </div>
    </AppLayout>
  );
}
