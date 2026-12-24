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
import { useLanguage } from '../context/LanguageContext';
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
  const { t } = useLanguage();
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
    <div className="min-h-screen flex flex-col bg-[#070B0E] text-[#F1F5F9]">
      <Navbar />
      <PageTransition className="flex-1 mx-auto w-full max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="grid gap-10 lg:grid-cols-12 lg:items-start">
          <div className="lg:col-span-5 space-y-6 lg:pt-6">
            <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#10B981]">
              {t.nav.workspace}
            </p>
            <h1 className="font-display text-4xl font-bold leading-[0.98] text-[#F1F5F9] sm:text-5xl">
              {t.auth.registerTitle}
            </h1>
            <p className="text-sm leading-relaxed text-[#94A3B8]">{t.auth.registerDesc}</p>
            <ul className="space-y-3 pt-2 text-xs font-medium text-[#F1F5F9]">
              {[
                'OCR document extraction & organized history',
                'Personalized scheme checklists',
                'Smart pre-filled application drafts',
                'Direct links to official .gov.in portals',
              ].map((item) => (
                <li key={item} className="flex items-center gap-2.5">
                  <CheckCircle2 className="h-4 w-4 text-[#10B981] shrink-0" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="lg:col-span-7 rounded-3xl border border-white/10 bg-[#121B20] p-6 sm:p-10 shadow-2xl">
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
              <div className="grid gap-4 sm:grid-cols-2">
                <FormField label={t.auth.fullName} error={errors.fullName?.message} required>
                  <input
                    type="text"
                    {...register('fullName')}
                    placeholder="Ramesh Kumar Reddy"
                    className="w-full rounded-xl border border-white/15 bg-[#0D1418] px-3.5 py-2.5 text-sm text-[#F1F5F9] focus:border-[#10B981] focus:outline-none"
                  />
                </FormField>

                <FormField label={t.auth.emailLabel} error={errors.email?.message} required>
                  <input
                    type="email"
                    {...register('email')}
                    placeholder="name@example.in"
                    className="w-full rounded-xl border border-white/15 bg-[#0D1418] px-3.5 py-2.5 text-sm text-[#F1F5F9] focus:border-[#10B981] focus:outline-none"
                  />
                </FormField>

                <FormField label={t.auth.mobile} error={errors.phone?.message} required>
                  <input
                    type="tel"
                    {...register('phone')}
                    placeholder="+91 98765 43210"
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
              </div>

              <FormField label={t.auth.preferredLang} error={errors.preferredLanguage?.message} required>
                <select
                  {...register('preferredLanguage')}
                  className="w-full rounded-xl border border-white/15 bg-[#0D1418] px-3.5 py-2.5 text-sm text-[#F1F5F9] focus:border-[#10B981] focus:outline-none"
                >
                  <option value="en">English</option>
                  <option value="hi">हिन्दी (Hindi)</option>
                  <option value="te">తెలుగు (Telugu)</option>
                </select>
              </FormField>

              <div className="grid gap-4 sm:grid-cols-2">
                <FormField label={t.auth.passwordLabel} error={errors.password?.message} required>
                  <div className="relative">
                    <input
                      type={showPassword ? 'text' : 'password'}
                      {...register('password')}
                      placeholder="Minimum 6 characters"
                      className="w-full rounded-xl border border-white/15 bg-[#0D1418] px-3.5 py-2.5 pr-10 text-sm text-[#F1F5F9] focus:border-[#10B981] focus:outline-none"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword((v) => !v)}
                      className="absolute right-3 top-2.5 text-[#94A3B8]"
                      aria-label={showPassword ? 'Hide password' : 'Show password'}
                    >
                      {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </button>
                  </div>
                </FormField>

                <FormField label={t.auth.confirmPassword} error={errors.confirmPassword?.message} required>
                  <input
                    type={showPassword ? 'text' : 'password'}
                    {...register('confirmPassword')}
                    placeholder="Re-enter password"
                    className="w-full rounded-xl border border-white/15 bg-[#0D1418] px-3.5 py-2.5 text-sm text-[#F1F5F9] focus:border-[#10B981] focus:outline-none"
                  />
                </FormField>
              </div>

              <label className="flex items-start gap-2.5 pt-1 text-xs text-[#94A3B8] cursor-pointer">
                <input
                  type="checkbox"
                  {...register('termsAccepted')}
                  className="mt-0.5 rounded border-white/20 accent-[#10B981]"
                />
                <span>{t.auth.acceptTerms}</span>
              </label>
              {errors.termsAccepted && (
                <p className="text-xs font-medium text-[#EF4444]">{errors.termsAccepted.message}</p>
              )}

              <button
                type="submit"
                disabled={isSubmitting}
                className="flex w-full items-center justify-center gap-2 rounded-full bg-[#10B981] py-3.5 text-sm font-bold text-[#070B0E] hover:bg-[#34D399] disabled:opacity-60 transition-colors"
              >
                {isSubmitting ? t.auth.creatingAccount : t.auth.createAccountBtn}
                <ArrowRight className="h-4 w-4" />
              </button>
            </form>

            <p className="mt-5 border-t border-white/10 pt-4 text-center text-xs text-[#94A3B8]">
              {t.auth.haveAccount}{' '}
              <Link to="/login" className="font-bold text-[#10B981] hover:underline">
                {t.nav.login}
              </Link>
            </p>
          </div>
        </div>
      </PageTransition>
    </div>
  );
}
