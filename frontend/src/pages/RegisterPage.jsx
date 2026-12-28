import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Link, useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import { Eye, EyeOff, CheckCircle2, ArrowRight, AlertCircle, ShieldCheck } from 'lucide-react';
import Navbar from '../components/Navbar';
import FormField from '../components/FormField';
import { useLanguage } from '../context/LanguageContext';
import { authService } from '../services/domainServices';
import { INDIAN_STATES_AND_UTS } from '../data/geography';
import { PageTransition } from '../components/animations/MotionPrimitives';

const registerSchema = z
  .object({
    fullName: z.string().min(3, 'Full name must be at least 3 characters'),
    email: z.string().email('Enter a valid email address'),
    phone: z.string().min(10, 'Enter a valid 10-digit mobile number'),
    state: z.string().min(2, 'Select your state'),
    preferredLanguage: z.enum(['en', 'hi', 'te']),
    password: z
      .string()
      .min(8, 'Password must be at least 8 characters')
      .regex(/[A-Za-z]/, 'Password must contain at least one letter')
      .regex(/\d/, 'Password must contain at least one number'),
    confirmPassword: z.string().min(8, 'Please confirm your password'),
    termsAccepted: z.literal(true, {
      errorMap: () => ({ message: 'Please accept the citizen terms & privacy notice' }),
    }),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: 'Passwords do not match',
    path: ['confirmPassword'],
  });

function getPasswordStrength(pw = '') {
  let score = 0;
  if (pw.length >= 8) score += 1;
  if (/[A-Za-z]/.test(pw) && /\d/.test(pw)) score += 1;
  if (/[^A-Za-z0-9]/.test(pw) || pw.length >= 12) score += 1;
  return score;
}

export default function RegisterPage() {
  const { t } = useLanguage();
  const navigate = useNavigate();
  const [showPassword, setShowPassword] = useState(false);
  const [submitError, setSubmitError] = useState('');

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      state: 'Andhra Pradesh',
      preferredLanguage: 'en',
      termsAccepted: false,
    },
  });

  const pwValue = watch('password', '');
  const strength = getPasswordStrength(pwValue);

  const onSubmit = async (data) => {
    setSubmitError('');
    try {
      const payload = {
        full_name: data.fullName.trim(),
        email: data.email.trim(),
        phone: data.phone.trim(),
        state: data.state,
        preferred_language: data.preferredLanguage,
        password: data.password,
      };
      const res = await authService.initiateRegister(payload);
      if (res?.access_token) {
        toast.success('Account created. You can now sign in.');
        navigate('/login', { state: { email: data.email.trim() } });
        return;
      }
      toast.success('6-digit verification code sent to your email!');
      navigate('/verify-otp', {
        state: {
          email: data.email.trim(),
          purpose: 'register',
          password: data.password,
          fullName: data.fullName.trim(),
          phone: data.phone.trim(),
          state: data.state,
          preferredLanguage: data.preferredLanguage,
          expiresIn: res?.expires_in || 300,
          resendCooldown: res?.resend_cooldown || 45,
        },
      });
    } catch (err) {
      const msg = err.message || 'Registration failed. Please check your details and try again.';
      setSubmitError(msg);
      toast.error(msg);
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#F5F9FC] text-[#1E293B]">
      <Navbar />
      <PageTransition className="flex-1 mx-auto w-full max-w-6xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid gap-10 lg:grid-cols-12 lg:items-start">
          <div className="lg:col-span-5 space-y-6 lg:pt-6">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-[#10243A]/20 bg-[#E8F1FA] px-3.5 py-1 text-[11px] font-bold uppercase tracking-[0.16em] text-[#10243A]">
              <ShieldCheck className="h-3.5 w-3.5" /> {t.nav.workspace}
            </span>
            <h1 className="font-display text-4xl leading-[1.06] text-[#10243A] sm:text-5xl">
              {t.auth.registerTitle}
            </h1>
            <p className="text-sm leading-relaxed text-[#607184]">{t.auth.registerDesc}</p>
            <ul className="space-y-3 pt-2 text-xs font-medium text-[#1E293B]">
              {[
                'Private encrypted Document Vault with OCR (EN / HI / TE)',
                'Personalized Central & State scheme discovery',
                'Deterministic eligibility checks with source citations',
                'Smart application drafts & document checklists',
              ].map((item) => (
                <li key={item} className="flex items-center gap-2.5">
                  <CheckCircle2 className="h-4 w-4 text-[#278567] shrink-0" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="lg:col-span-7 rounded-3xl border border-[#10243A]/14 bg-white p-6 sm:p-10 shadow-sm">
            {submitError && (
              <div
                className="mb-5 flex items-start gap-2.5 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-800"
                role="alert"
              >
                <AlertCircle className="h-4 w-4 shrink-0 mt-0.5 text-red-600" />
                <span>{submitError}</span>
              </div>
            )}

            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
              <div className="grid gap-4 sm:grid-cols-2">
                <FormField label={t.auth.fullName} error={errors.fullName?.message} required>
                  <input
                    type="text"
                    autoComplete="name"
                    {...register('fullName')}
                    placeholder="Ramesh Kumar Reddy"
                    className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3.5 py-2.5 text-sm text-[#1E293B] focus:border-[#10243A] focus:bg-white focus:outline-none"
                  />
                </FormField>

                <FormField label={t.auth.emailLabel} error={errors.email?.message} required>
                  <input
                    type="email"
                    autoComplete="email"
                    {...register('email')}
                    placeholder="name@example.in"
                    className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3.5 py-2.5 text-sm text-[#1E293B] focus:border-[#10243A] focus:bg-white focus:outline-none"
                  />
                </FormField>

                <FormField label={t.auth.mobile} error={errors.phone?.message} required>
                  <input
                    type="tel"
                    autoComplete="tel"
                    {...register('phone')}
                    placeholder="+91 98765 43210"
                    className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3.5 py-2.5 text-sm text-[#1E293B] focus:border-[#10243A] focus:bg-white focus:outline-none"
                  />
                </FormField>

                <FormField label={t.auth.state} error={errors.state?.message} required>
                  <select
                    {...register('state')}
                    className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3.5 py-2.5 text-sm text-[#1E293B] focus:border-[#10243A] focus:bg-white focus:outline-none"
                  >
                    {INDIAN_STATES_AND_UTS.map((st) => (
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
                  className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3.5 py-2.5 text-sm text-[#1E293B] focus:border-[#10243A] focus:bg-white focus:outline-none"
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
                      autoComplete="new-password"
                      {...register('password')}
                      placeholder="Min 8 chars, letter + digit"
                      className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3.5 py-2.5 pr-10 text-sm text-[#1E293B] focus:border-[#10243A] focus:bg-white focus:outline-none"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword((v) => !v)}
                      className="absolute right-3 top-2.5 text-[#607184]"
                      aria-label={showPassword ? 'Hide password' : 'Show password'}
                    >
                      {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </button>
                  </div>
                  {pwValue && (
                    <div className="mt-1.5 flex items-center gap-1.5">
                      {[1, 2, 3].map((lvl) => (
                        <span
                          key={lvl}
                          className={`h-1 flex-1 rounded-full ${
                            strength >= lvl
                              ? strength === 3
                                ? 'bg-[#278567]'
                                : strength === 2
                                  ? 'bg-[#A9DCC7]'
                                  : 'bg-red-400'
                              : 'bg-[#EEECE3]'
                          }`}
                        />
                      ))}
                    </div>
                  )}
                </FormField>

                <FormField label={t.auth.confirmPassword} error={errors.confirmPassword?.message} required>
                  <input
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="new-password"
                    {...register('confirmPassword')}
                    placeholder="Re-enter password"
                    className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3.5 py-2.5 text-sm text-[#1E293B] focus:border-[#10243A] focus:bg-white focus:outline-none"
                  />
                </FormField>
              </div>

              <label className="flex items-start gap-2.5 pt-1 text-xs text-[#607184] cursor-pointer">
                <input
                  type="checkbox"
                  {...register('termsAccepted')}
                  className="mt-0.5 rounded border-[#10243A]/30 accent-[#10243A]"
                />
                <span>{t.auth.acceptTerms}</span>
              </label>
              {errors.termsAccepted && (
                <p className="text-xs font-medium text-red-600">{errors.termsAccepted.message}</p>
              )}

              <button
                type="submit"
                disabled={isSubmitting}
                className="flex w-full items-center justify-center gap-2 rounded-full bg-[#10243A] py-3.5 text-sm font-semibold text-[#F5F9FC] hover:bg-[#245B9B] disabled:opacity-60 transition-colors"
              >
                {isSubmitting ? t.auth.creatingAccount : t.auth.createAccountBtn}
                <ArrowRight className="h-4 w-4" />
              </button>
            </form>

            <p className="mt-5 border-t border-[#10243A]/10 pt-4 text-center text-xs text-[#607184]">
              {t.auth.haveAccount}{' '}
              <Link to="/login" className="font-bold text-[#10243A] hover:underline">
                {t.nav.login}
              </Link>
            </p>
          </div>
        </div>
      </PageTransition>
    </div>
  );
}
