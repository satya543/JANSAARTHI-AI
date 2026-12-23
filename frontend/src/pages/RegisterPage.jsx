import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Link, useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import { Eye, EyeOff, CheckCircle2, ArrowRight } from 'lucide-react';
import Navbar from '../components/Navbar';
import FormField from '../components/FormField';
import { useAuth } from '../context/AuthContext';
import { INDIAN_STATES } from '../services/mockData';
import { PageTransition } from '../components/animations/MotionPrimitives';

const registerSchema = z
  .object({
    fullName: z.string().min(3, 'Full name must be at least 3 characters'),
    email: z.string().email('Enter a valid email address'),
    phone: z.string().min(10, 'Enter a valid 10-digit mobile number'),
    state: z.string().min(2, 'Select your state'),
    preferredLanguage: z.enum(['en', 'hi', 'te']),
    password: z.string().min(6, 'Password must be at least 6 characters'),
    confirmPassword: z.string().min(6, 'Please confirm your password'),
    termsAccepted: z.literal(true, {
      errorMap: () => ({ message: 'Please accept the citizen terms & privacy notice' }),
    }),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: 'Passwords do not match',
    path: ['confirmPassword'],
  });

export default function RegisterPage() {
  const { register: registerUser } = useAuth();
  const navigate = useNavigate();
  const [showPassword, setShowPassword] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      state: 'Andhra Pradesh',
      preferredLanguage: 'en',
      termsAccepted: false,
    },
  });

  const onSubmit = async (data) => {
    try {
      await registerUser({
        fullName: data.fullName,
        email: data.email,
        phone: data.phone,
        state: data.state,
        preferredLanguage: data.preferredLanguage,
        password: data.password,
      });
      toast.success('Citizen account created!');
      navigate('/dashboard');
    } catch (err) {
      toast.error(err.message || 'Registration failed');
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#DCE3C8]">
      <Navbar />
      <PageTransition className="flex-1 mx-auto w-full max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="grid gap-10 lg:grid-cols-12 lg:items-start">
          {/* Left Editorial Summary */}
          <div className="lg:col-span-5 space-y-6 lg:pt-6">
            <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#405B43]">
              New Citizen Onboarding
            </p>
            <h1 className="font-heading text-5xl font-extrabold uppercase leading-[0.95] text-[#293F30]">
              Create Your Citizen Vault.
            </h1>
            <p className="text-sm leading-relaxed text-[#30352F]">
              One unified profile to store your verified certificates, check scheme eligibility,
              and ask questions in English, Hindi, or Telugu.
            </p>
            <ul className="space-y-3 pt-2 text-xs font-medium text-[#293F30]">
              {[
                'OCR document extraction & organized history',
                'Personalized scheme checklists',
                'Smart pre-filled application drafts',
                'Direct links to official .gov.in portals',
              ].map((item) => (
                <li key={item} className="flex items-center gap-2.5">
                  <CheckCircle2 className="h-4 w-4 text-[#405B43] shrink-0" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Right Warm Ivory Registration Form */}
          <div className="lg:col-span-7 rounded-3xl border border-[#B7C5A5] bg-[#F5F2E8] p-6 sm:p-10 shadow-sm">
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
              <FormField label="Full Name (as per Aadhaar)" error={errors.fullName?.message} required>
                <input
                  type="text"
                  {...register('fullName')}
                  className="w-full rounded-xl border border-[#B7C5A5] bg-white px-4 py-2.5 text-sm focus:border-[#405B43] focus:outline-none"
                  placeholder="e.g. Ramesh Kumar Reddy"
                />
              </FormField>

              <div className="grid gap-4 sm:grid-cols-2">
                <FormField label="Email Address" error={errors.email?.message} required>
                  <input
                    type="email"
                    {...register('email')}
                    className="w-full rounded-xl border border-[#B7C5A5] bg-white px-4 py-2.5 text-sm focus:border-[#405B43] focus:outline-none"
                    placeholder="name@example.in"
                  />
                </FormField>
                <FormField label="Mobile Number" error={errors.phone?.message} required>
                  <input
                    type="tel"
                    {...register('phone')}
                    className="w-full rounded-xl border border-[#B7C5A5] bg-white px-4 py-2.5 text-sm focus:border-[#405B43] focus:outline-none"
                    placeholder="+91 98765 43210"
                  />
                </FormField>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <FormField label="State / UT" error={errors.state?.message} required>
                  <select
                    {...register('state')}
                    className="w-full rounded-xl border border-[#B7C5A5] bg-white px-4 py-2.5 text-sm focus:border-[#405B43] focus:outline-none"
                  >
                    {INDIAN_STATES.map((st) => (
                      <option key={st} value={st}>
                        {st}
                      </option>
                    ))}
                  </select>
                </FormField>

                <FormField label="Preferred Language" error={errors.preferredLanguage?.message}>
                  <select
                    {...register('preferredLanguage')}
                    className="w-full rounded-xl border border-[#B7C5A5] bg-white px-4 py-2.5 text-sm focus:border-[#405B43] focus:outline-none"
                  >
                    <option value="en">English</option>
                    <option value="hi">हिन्दी (Hindi)</option>
                    <option value="te">తెలుగు (Telugu)</option>
                  </select>
                </FormField>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <FormField label="Password" error={errors.password?.message} required>
                  <div className="relative">
                    <input
                      type={showPassword ? 'text' : 'password'}
                      {...register('password')}
                      className="w-full rounded-xl border border-[#B7C5A5] bg-white px-4 py-2.5 pr-10 text-sm focus:border-[#405B43] focus:outline-none"
                      placeholder="Minimum 6 characters"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword((v) => !v)}
                      className="absolute right-3 top-2.5 text-[#405B43]"
                      aria-label={showPassword ? 'Hide password' : 'Show password'}
                    >
                      {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </button>
                  </div>
                </FormField>

                <FormField label="Confirm Password" error={errors.confirmPassword?.message} required>
                  <input
                    type={showPassword ? 'text' : 'password'}
                    {...register('confirmPassword')}
                    className="w-full rounded-xl border border-[#B7C5A5] bg-white px-4 py-2.5 text-sm focus:border-[#405B43] focus:outline-none"
                    placeholder="Re-enter password"
                  />
                </FormField>
              </div>

              <div className="rounded-xl border border-[#D8D0BD] bg-[#E8EDDC]/60 p-3.5">
                <label className="flex items-start gap-2.5 text-xs text-[#30352F] cursor-pointer">
                  <input
                    type="checkbox"
                    {...register('termsAccepted')}
                    className="mt-0.5 rounded accent-[#405B43]"
                  />
                  <span>
                    I agree to the Citizen Privacy Notice and understand JANSAARTHI-AI assists with
                    preparation before official <span className="font-mono">.gov.in</span> submission.
                  </span>
                </label>
                {errors.termsAccepted && (
                  <p className="mt-1 text-xs font-medium text-[#8A3B32]">
                    {errors.termsAccepted.message}
                  </p>
                )}
              </div>

              <button
                type="submit"
                disabled={isSubmitting}
                className="flex w-full items-center justify-center gap-2 rounded-full bg-[#405B43] py-3.5 text-sm font-semibold text-[#F5F2E8] hover:bg-[#293F30] disabled:opacity-60 transition-colors"
              >
                {isSubmitting ? 'Creating Account...' : 'Create Citizen Account'}
                <ArrowRight className="h-4 w-4" />
              </button>
            </form>

            <p className="mt-5 text-center text-xs text-[#30352F]">
              Already registered?{' '}
              <Link to="/login" className="font-bold text-[#405B43] hover:underline">
                Sign in here
              </Link>
            </p>
          </div>
        </div>
      </PageTransition>
    </div>
  );
}
