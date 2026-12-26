import { useEffect, useState } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import toast from 'react-hot-toast';
import { FileCheck2, Send, AlertCircle } from 'lucide-react';
import AppLayout from '../components/AppLayout';
import FormField from '../components/FormField';
import StateSelect from '../components/StateSelect';
import DistrictSelect from '../components/DistrictSelect';
import { useAuth } from '../context/AuthContext';
import { applicationService, schemeService } from '../services/domainServices';

const applySchema = z.object({
  schemeId: z.string().min(1, 'Please select a government scheme'),
  applicantName: z.string().min(2, 'Applicant name is required'),
  phone: z.string().min(10, 'Valid mobile number required'),
  state: z.string().min(2, 'Select your state'),
  district: z.string().optional(),
  aadhaarLast4: z.string().optional(),
  notes: z.string().optional(),
  declaration: z.literal(true, {
    errorMap: () => ({ message: 'Please confirm the citizen review declaration' }),
  }),
});

export default function SmartApplyPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [schemes, setSchemes] = useState([]);
  const [submitError, setSubmitError] = useState('');

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(applySchema),
    defaultValues: {
      schemeId: searchParams.get('scheme') || '',
      applicantName: user?.full_name || user?.fullName || '',
      phone: user?.phone || '',
      state: user?.state || 'Andhra Pradesh',
      district: user?.district || '',
      aadhaarLast4: '',
      notes: '',
      declaration: false,
    },
  });

  const selectedState = watch('state');

  useEffect(() => {
    let active = true;
    schemeService
      .getSchemes({ page_size: 25 })
      .then((res) => {
        if (!active) return;
        const list = res.items || res.schemes || [];
        setSchemes(list);
        if (!searchParams.get('scheme') && list.length > 0) {
          setValue('schemeId', list[0].id);
        }
      })
      .catch(() => {
        if (active) setSchemes([]);
      });
    return () => {
      active = false;
    };
  }, [searchParams, setValue]);

  const onSubmit = async (data) => {
    setSubmitError('');
    try {
      // Canonical FastAPI ApplicationCreateRequest payload (snake_case)
      const payload = {
        scheme_id: data.schemeId,
        documents: [],
        form_data: {
          applicant_name: data.applicantName.trim(),
          phone: data.phone.trim(),
          state: data.state,
          district: data.district || null,
          aadhaar_last4: data.aadhaarLast4 ? data.aadhaarLast4.slice(-4) : null,
        },
        notes: data.notes?.trim() || null,
      };
      const res = await applicationService.submitApplication(payload);
      const refNum = res?.application_number || res?.application?.referenceNumber || 'DRAFT';
      toast.success(`Application draft ${refNum} saved! Review your checklist before official portal submission.`);
      navigate('/checklist?scheme=' + encodeURIComponent(data.schemeId));
    } catch (err) {
      const msg = err.message || 'Unable to save application draft.';
      setSubmitError(msg);
      toast.error(msg);
    }
  };

  return (
    <AppLayout>
      <div className="mx-auto max-w-4xl space-y-6">
        <div className="rounded-3xl border border-[#173B32]/12 bg-white p-6 sm:p-8">
          <p className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-[0.16em] text-[#245B4A]">
            <FileCheck2 className="h-4 w-4" /> Scheme Application Preparation
          </p>
          <h1 className="font-display mt-1 text-3xl text-[#173B32] sm:text-4xl">
            Smart Application Draft Assistant
          </h1>
          <p className="mt-1 text-sm text-[#727B73]">
            Prefills only verified details from your citizen profile. No fake identities, and drafts are never auto-submitted.
          </p>
        </div>

        <form
          onSubmit={handleSubmit(onSubmit)}
          className="rounded-3xl border border-[#173B32]/12 bg-white p-6 sm:p-8 space-y-5"
          noValidate
        >
          {submitError && (
            <div className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-800" role="alert">
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
              <span>{submitError}</span>
            </div>
          )}

          <FormField label="Target Government Scheme" error={errors.schemeId?.message} required>
            <select
              {...register('schemeId')}
              className="w-full rounded-xl border border-[#173B32]/20 bg-[#F8F6EF] px-3.5 py-2.5 text-sm text-[#222C28] focus:border-[#173B32] focus:bg-white focus:outline-none"
            >
              <option value="">Select a scheme</option>
              {schemes.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
          </FormField>

          <div className="grid gap-4 sm:grid-cols-2">
            <FormField label="Applicant Full Name" error={errors.applicantName?.message} required>
              <input
                type="text"
                {...register('applicantName')}
                placeholder="Enter your legal name"
                className="w-full rounded-xl border border-[#173B32]/20 bg-[#F8F6EF] px-3.5 py-2.5 text-sm focus:border-[#173B32] focus:bg-white focus:outline-none"
              />
            </FormField>

            <FormField label="Mobile Number" error={errors.phone?.message} required>
              <input
                type="tel"
                {...register('phone')}
                placeholder="+91 98765 43210"
                className="w-full rounded-xl border border-[#173B32]/20 bg-[#F8F6EF] px-3.5 py-2.5 text-sm focus:border-[#173B32] focus:bg-white focus:outline-none"
              />
            </FormField>

            <FormField label="State / Union Territory" error={errors.state?.message} required>
              <StateSelect registerProps={register('state')} />
            </FormField>

            <FormField label="District (Optional)">
              <DistrictSelect stateName={selectedState} registerProps={register('district')} />
            </FormField>

            <FormField label="Aadhaar Last 4 Digits (Optional, Masked)">
              <input
                type="text"
                maxLength={4}
                {...register('aadhaarLast4')}
                placeholder="e.g., last 4 digits only"
                className="w-full rounded-xl border border-[#173B32]/20 bg-[#F8F6EF] px-3.5 py-2.5 text-sm focus:border-[#173B32] focus:bg-white focus:outline-none"
              />
            </FormField>

            <FormField label="Preparation Notes (Optional)">
              <input
                type="text"
                {...register('notes')}
                placeholder="Any notes for your application checklist"
                className="w-full rounded-xl border border-[#173B32]/20 bg-[#F8F6EF] px-3.5 py-2.5 text-sm focus:border-[#173B32] focus:bg-white focus:outline-none"
              />
            </FormField>
          </div>

          <label className="flex items-start gap-2.5 pt-2 text-xs text-[#52605B] cursor-pointer">
            <input type="checkbox" {...register('declaration')} className="mt-0.5 accent-[#173B32]" />
            <span>I understand JANSAARTHI-AI saves a preparation draft only and does not submit applications to government portals automatically.</span>
          </label>
          {errors.declaration && (
            <p className="text-xs font-medium text-red-600">{errors.declaration.message}</p>
          )}

          <button
            type="submit"
            disabled={isSubmitting}
            className="inline-flex items-center gap-2 rounded-full bg-[#173B32] px-6 py-3 text-sm font-semibold text-[#F8F6EF] hover:bg-[#245B4A] disabled:opacity-60"
          >
            <Send className="h-4 w-4" />
            {isSubmitting ? 'Saving Draft…' : 'Save Application Draft'}
          </button>
        </form>
      </div>
    </AppLayout>
  );
}
