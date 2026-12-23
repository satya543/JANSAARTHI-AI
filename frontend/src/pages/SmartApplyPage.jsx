import { useState } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import toast from 'react-hot-toast';
import { Sparkles, Send } from 'lucide-react';
import AppLayout from '../components/AppLayout';
import FormField from '../components/FormField';
import { useAuth } from '../context/AuthContext';
import { applicationService } from '../services/domainServices';
import { INDIAN_STATES, MOCK_SCHEMES } from '../services/mockData';

const applySchema = z.object({
  schemeId: z.string().min(1),
  applicantName: z.string().min(3, 'Applicant name is required'),
  aadhaarLast4: z.string().regex(/^\d{4}$/, 'Enter last 4 digits of Aadhaar'),
  phone: z.string().min(10, 'Valid mobile number required'),
  state: z.string().min(2),
  district: z.string().min(2, 'District is required'),
  bankAccount: z.string().min(8, 'Enter valid bank account number'),
  ifscCode: z
    .string()
    .regex(/^[A-Z]{4}0[A-Z0-9]{6}$/, 'Enter valid 11-char IFSC (e.g. SBIN0001234)'),
  declaration: z.literal(true, {
    errorMap: () => ({ message: 'Please confirm the citizen declaration' }),
  }),
});

export default function SmartApplyPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const defaultScheme = searchParams.get('scheme') || MOCK_SCHEMES[0].id;
  const [autoFilled, setAutoFilled] = useState(false);

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(applySchema),
    defaultValues: {
      schemeId: defaultScheme,
      applicantName: user?.fullName || '',
      aadhaarLast4: '4829',
      phone: user?.phone || '',
      state: user?.state || 'Andhra Pradesh',
      district: user?.district || 'Guntur',
      bankAccount: '',
      ifscCode: '',
      declaration: false,
    },
  });

  const handleAutoFillFromVault = () => {
    setValue('applicantName', user?.fullName || 'Ramesh Kumar Reddy');
    setValue('aadhaarLast4', '4829');
    setValue('district', user?.district || 'Guntur');
    setValue('bankAccount', '389100452910');
    setValue('ifscCode', 'SBIN0004120');
    setAutoFilled(true);
    toast.success('Pre-filled fields from verified Citizen Vault!');
  };

  const onSubmit = async (data) => {
    try {
      const res = await applicationService.submitApplication({
        schemeId: data.schemeId,
        formData: data,
      });
      toast.success(`Application ${res.application.referenceNumber} submitted!`);
      navigate('/tracker');
    } catch (err) {
      toast.error(err.message || 'Submission failed');
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-[#405B43]">
              Smart Copilot
            </p>
            <h1 className="font-heading mt-1 text-3xl font-extrabold uppercase text-[#293F30] sm:text-4xl">
              Smart Application Form Assistant
            </h1>
            <p className="text-sm text-[#30352F]/80">
              Auto-fill verified citizen details and prepare error-free scheme submissions.
            </p>
          </div>
          <button
            type="button"
            onClick={handleAutoFillFromVault}
            className="inline-flex items-center gap-2 rounded-full border border-[#405B43] bg-[#DCE3C8] px-5 py-2 text-xs font-bold text-[#293F30] hover:bg-[#B7C5A5]"
          >
            <Sparkles className="h-4 w-4" />
            {autoFilled ? 'Vault Fields Applied' : 'Auto-Fill from Vault'}
          </button>
        </div>

        <form
          onSubmit={handleSubmit(onSubmit)}
          className="rounded-2xl border border-[#B7C5A5] bg-[#F5F2E8] p-6 space-y-5"
          noValidate
        >
          <FormField label="Target Government Scheme" error={errors.schemeId?.message} required>
            <select
              {...register('schemeId')}
              className="w-full rounded-xl border border-[#B7C5A5] bg-white px-3.5 py-2.5 text-sm font-semibold text-[#293F30] focus:border-[#405B43] focus:outline-none"
            >
              {MOCK_SCHEMES.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.code} — {s.name}
                </option>
              ))}
            </select>
          </FormField>

          <div className="grid gap-4 sm:grid-cols-2">
            <FormField label="Applicant Full Name" error={errors.applicantName?.message} required>
              <input
                type="text"
                {...register('applicantName')}
                className="w-full rounded-xl border border-[#B7C5A5] bg-white px-3.5 py-2.5 text-sm focus:border-[#405B43] focus:outline-none"
              />
            </FormField>

            <FormField label="Aadhaar Last 4 Digits" error={errors.aadhaarLast4?.message} required>
              <input
                type="text"
                maxLength={4}
                {...register('aadhaarLast4')}
                className="w-full rounded-xl border border-[#B7C5A5] bg-white px-3.5 py-2.5 text-sm focus:border-[#405B43] focus:outline-none"
              />
            </FormField>

            <FormField label="Mobile Number" error={errors.phone?.message} required>
              <input
                type="tel"
                {...register('phone')}
                className="w-full rounded-xl border border-[#B7C5A5] bg-white px-3.5 py-2.5 text-sm focus:border-[#405B43] focus:outline-none"
              />
            </FormField>

            <FormField label="State" error={errors.state?.message} required>
              <select
                {...register('state')}
                className="w-full rounded-xl border border-[#B7C5A5] bg-white px-3.5 py-2.5 text-sm focus:border-[#405B43] focus:outline-none"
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
                className="w-full rounded-xl border border-[#B7C5A5] bg-white px-3.5 py-2.5 text-sm focus:border-[#405B43] focus:outline-none"
              />
            </FormField>

            <FormField label="DBT Bank Account Number" error={errors.bankAccount?.message} required>
              <input
                type="text"
                {...register('bankAccount')}
                placeholder="Enter account number"
                className="w-full rounded-xl border border-[#B7C5A5] bg-white px-3.5 py-2.5 text-sm focus:border-[#405B43] focus:outline-none"
              />
            </FormField>

            <FormField label="Bank IFSC Code" error={errors.ifscCode?.message} required>
              <input
                type="text"
                {...register('ifscCode')}
                placeholder="e.g. SBIN0004120"
                className="w-full rounded-xl border border-[#B7C5A5] bg-white px-3.5 py-2.5 text-sm uppercase focus:border-[#405B43] focus:outline-none"
              />
            </FormField>
          </div>

          <div className="rounded-xl border border-[#D8D0BD] bg-[#E8EDDC]/60 p-4">
            <label className="flex items-start gap-2.5 text-xs text-[#30352F] cursor-pointer">
              <input
                type="checkbox"
                {...register('declaration')}
                className="mt-0.5 rounded accent-[#405B43]"
              />
              <span>
                I hereby declare that all information provided is true and matches my official
                documents.
              </span>
            </label>
            {errors.declaration && (
              <p className="mt-1 text-xs font-medium text-[#8A3B32]">
                {errors.declaration.message}
              </p>
            )}
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="inline-flex items-center gap-2 rounded-full bg-[#405B43] px-6 py-3 text-sm font-semibold text-[#F5F2E8] hover:bg-[#293F30] disabled:opacity-60"
          >
            <Send className="h-4 w-4" />
            {isSubmitting ? 'Submitting Application...' : 'Submit Application Draft'}
          </button>
        </form>
      </div>
    </AppLayout>
  );
}
