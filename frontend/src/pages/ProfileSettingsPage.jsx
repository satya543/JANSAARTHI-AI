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
  annualIncome: z.coerce.number().min(0),
  category: z.enum(['General', 'OBC', 'SC', 'ST', 'EWS']),
  occupation: z.enum(['Farmer', 'Student', 'MSME', 'Daily Wage', 'Salaried', 'Unemployed']),
  preferredLanguage: z.enum(['en', 'hi', 'te']),
});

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
      fullName: user?.fullName || '',
      phone: user?.phone || '',
      state: user?.state || 'Andhra Pradesh',
      district: user?.district || 'Guntur',
      annualIncome: user?.annualIncome || 185000,
      category: user?.category || 'OBC',
      occupation: user?.occupation || 'Farmer',
      preferredLanguage: user?.preferredLanguage || 'en',
    },
  });

  const onSubmit = async (data) => {
    try {
      await updateUserProfile(data);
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
          <h1 className="text-2xl font-extrabold text-navy-800">User Profile &amp; Settings</h1>
          <p className="text-sm text-slate-600">
            Manage your citizen demographic profile and preferred portal language.
          </p>
        </div>

        <form
          onSubmit={handleSubmit(onSubmit)}
          className="rounded-2xl border border-slate-200 bg-white p-6 shadow-2xs space-y-5 max-w-3xl"
        >
          <div className="grid gap-4 sm:grid-cols-2">
            <FormField label="Full Name" error={errors.fullName?.message} required>
              <input
                type="text"
                {...register('fullName')}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none"
              />
            </FormField>

            <FormField label="Mobile Number" error={errors.phone?.message} required>
              <input
                type="tel"
                {...register('phone')}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none"
              />
            </FormField>

            <FormField label="State / UT" error={errors.state?.message} required>
              <select
                {...register('state')}
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none"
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
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none"
              />
            </FormField>

            <FormField label="Annual Family Income (INR)" error={errors.annualIncome?.message}>
              <input
                type="number"
                {...register('annualIncome')}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none"
              />
            </FormField>

            <FormField label="Social Category" error={errors.category?.message}>
              <select
                {...register('category')}
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none"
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
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none"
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
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none"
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
            className="inline-flex items-center gap-2 rounded-xl bg-navy-800 px-6 py-3 text-sm font-bold text-white hover:bg-navy-700 disabled:opacity-60"
          >
            <Save className="h-4 w-4 text-teal-400" />
            {isSubmitting ? 'Saving...' : 'Save Settings'}
          </button>
        </form>
      </div>
    </AppLayout>
  );
}
