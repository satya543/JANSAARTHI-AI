import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import toast from 'react-hot-toast';
import { ArrowRight, Eye, EyeOff, Lock, ShieldCheck, AlertCircle } from 'lucide-react';
import Navbar from '../components/Navbar';
import FormField from '../components/FormField';
import { authService } from '../services/domainServices';
import { useLanguage } from '../context/LanguageContext';
import { PageTransition } from '../components/animations/MotionPrimitives';
import { HeroCivicIllustration } from '../components/CivicIllustrations';

const loginSchema = z.object({
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(6, 'Password must be at least 6 characters'),
  rememberMe: z.boolean().optional(),
});

export default function LoginPage() {
  const { t } = useLanguage();
  const navigate = useNavigate();
  const location = useLocation();
  const from = location.state?.from?.pathname || '/dashboard';
  const sessionExpired = Boolean(location.state?.sessionExpired);
  const [showPassword, setShowPassword] = useState(false);
  const [authError, setAuthError] = useState(
    sessionExpired
      ? { message: 'Your session expired. Please sign in again to continue.', code: 'token_expired' }
      : null
  );

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      email: '',
      password: '',
      rememberMe: true,
    },
  });

  const onSubmit = async (data) => {
    setAuthError(null);
    const cleanEmail = data.email.trim();
    try {
      const challenge = await authService.initiateLogin({
        email: cleanEmail,
        password: data.password,
      });
      toast.success('6-digit verification code sent to your email.');
      navigate('/verify-otp', {
        replace: true,
        state: {
          email: cleanEmail,
          password: data.password,
          purpose: 'login',
          expiresIn: challenge?.expires_in || 300,
          resendCooldown: Math.max(60, challenge?.resend_cooldown || 60),
          redirectTo: from,
        },
      });
    } catch (err) {
      const msg = err.message || 'Invalid email or password.';
      setAuthError({ message: msg, code: err.errorCode });
      toast.error(msg);
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#F5F9FC] text-[#1E293B]">
      <Navbar />
      <PageTransition className="flex-1 grid lg:grid-cols-12">
        <div className="relative hidden lg:flex lg:col-span-6 flex-col justify-between bg-[#10243A] p-12 text-[#F5F9FC]">
          <div className="space-y-4">
            <span className="inline-flex items-center gap-2 rounded-full border border-[#A9DCC7]/40 bg-[#245B9B] px-3.5 py-1 text-[11px] font-bold uppercase tracking-[0.18em] text-[#A9DCC7]">
              <ShieldCheck className="h-3.5 w-3.5" /> {t.nav.workspace}
            </span>
            <h2 className="font-display text-5xl leading-[1.06] text-[#F5F9FC]">
              Your Documents.<br />
              <span className="italic text-[#E8F1FA]">Your Schemes.</span><br />
              One Private Vault.
            </h2>
            <p className="max-w-md text-sm leading-relaxed text-[#E8F1FA]/85">
              Sign in with your verified citizen account to access 10,494+ indexed welfare schemes,
              multilingual AI assistance, and secure document storage.
            </p>
          </div>

          <div className="my-6 rounded-3xl bg-[#F5F9FC]/95 p-6 shadow-xl">
            <HeroCivicIllustration />
          </div>

          <p className="font-editorial italic text-lg text-[#A9DCC7]">{t.footer.quote}</p>
        </div>

        <div className="lg:col-span-6 flex items-center justify-center p-6 sm:p-12 bg-[#F5F9FC]">
          <div className="w-full max-w-md space-y-7 rounded-3xl border border-[#10243A]/14 bg-white p-7 sm:p-10 shadow-sm">
            <div>
              <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#245B9B]">
                {t.auth.welcomeBack}
              </p>
              <h1 className="font-display mt-1.5 text-3xl text-[#10243A] sm:text-4xl">
                {t.auth.signInTitle}
              </h1>
              <p className="mt-1.5 text-sm text-[#607184]">{t.auth.signInDesc}</p>
            </div>

            {authError && (
              <div
                className="flex items-start gap-2.5 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-800"
                role="alert"
              >
                <AlertCircle className="h-4 w-4 shrink-0 mt-0.5 text-red-600" />
                <div className="space-y-1">
                  <p className="font-semibold">{authError.message}</p>
                  {authError.code === 'email_not_verified' && (
                    <Link to="/verify-otp" className="underline font-bold text-[#10243A]">
                      Verify your email with a 6-digit OTP →
                    </Link>
                  )}
                </div>
              </div>
            )}

            <form onSubmit={handleSubmit(onSubmit)} className="space-y-5" noValidate>
              <FormField label={t.auth.emailLabel} error={errors.email?.message} required>
                <input
                  type="email"
                  autoComplete="email"
                  {...register('email')}
                  className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-4 py-3 text-sm text-[#1E293B] placeholder:text-[#607184]/60 focus:border-[#10243A] focus:bg-white focus:outline-none transition-colors"
                  placeholder="citizen@example.in"
                />
              </FormField>

              <FormField label={t.auth.passwordLabel} error={errors.password?.message} required>
                <div className="relative">
                  <input
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="current-password"
                    {...register('password')}
                    className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-4 py-3 pr-11 text-sm text-[#1E293B] placeholder:text-[#607184]/60 focus:border-[#10243A] focus:bg-white focus:outline-none transition-colors"
                    placeholder="••••••••"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((v) => !v)}
                    className="absolute right-3 top-3 text-[#607184] hover:text-[#10243A]"
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </FormField>

              <div className="flex items-center justify-between text-xs">
                <label className="inline-flex items-center gap-2 text-[#607184] cursor-pointer">
                  <input
                    type="checkbox"
                    {...register('rememberMe')}
                    className="rounded border-[#10243A]/30 accent-[#10243A]"
                  />
                  <span>{t.auth.rememberMe}</span>
                </label>
                <Link to="/forgot-password" className="font-semibold text-[#245B9B] hover:underline">
                  {t.auth.forgotPassword}
                </Link>
              </div>

              <button
                type="submit"
                disabled={isSubmitting}
                className="flex w-full items-center justify-center gap-2 rounded-full bg-[#10243A] py-3.5 text-sm font-semibold text-[#F5F9FC] shadow-sm hover:bg-[#245B9B] disabled:opacity-60 transition-colors"
              >
                <Lock className="h-4 w-4" />
                <span>{isSubmitting ? t.auth.signingIn : t.auth.signInBtn}</span>
                <ArrowRight className="h-4 w-4" />
              </button>
            </form>

            <p className="border-t border-[#10243A]/10 pt-5 text-center text-xs text-[#607184]">
              {t.auth.noAccount}{' '}
              <Link to="/register" className="font-bold text-[#10243A] hover:underline">
                {t.auth.createAccountLink}
              </Link>
            </p>
          </div>
        </div>
      </PageTransition>
    </div>
  );
}
