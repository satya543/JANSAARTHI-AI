import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import toast from 'react-hot-toast';
import { ArrowRight, Eye, EyeOff } from 'lucide-react';
import Navbar from '../components/Navbar';
import FormField from '../components/FormField';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { PageTransition } from '../components/animations/MotionPrimitives';
import authEditorialImg from '../assets/auth-editorial.jpg';

const loginSchema = z.object({
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(6, 'Password must be at least 6 characters'),
  rememberMe: z.boolean().optional(),
});

export default function LoginPage() {
  const { login } = useAuth();
  const { t } = useLanguage();
  const navigate = useNavigate();
  const location = useLocation();
  const from = location.state?.from?.pathname || '/dashboard';
  const [showPassword, setShowPassword] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      email: 'ramesh.citizen@example.in',
      password: 'password123',
      rememberMe: true,
    },
  });

  const onSubmit = async (data) => {
    try {
      await login({ email: data.email, password: data.password });
      toast.success('Welcome back to JANSAARTHI-AI');
      navigate(from, { replace: true });
    } catch (err) {
      toast.error(err.message || 'Sign in failed');
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#070B0E] text-[#F1F5F9]">
      <Navbar />
      <PageTransition className="flex-1 grid lg:grid-cols-12">
        <div className="relative hidden lg:flex lg:col-span-6 flex-col justify-between bg-[#0D1418] bg-ambient-glow p-12 border-r border-white/10">
          <div className="space-y-3">
            <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#10B981]">
              {t.nav.workspace}
            </p>
            <h2 className="font-display text-5xl font-bold leading-[0.98] text-[#F1F5F9]">
              Your Documents.
              <br />
              Your Schemes.
              <br />
              One Intelligent Vault.
            </h2>
          </div>

          <div className="my-8 overflow-hidden rounded-[2rem] border border-white/15 bg-[#121B20] p-2.5 shadow-2xl">
            <img
              src={authEditorialImg}
              alt="Minimalist citizen workspace"
              className="h-80 w-full rounded-[1.5rem] object-cover"
            />
          </div>

          <p className="font-editorial italic text-xl text-[#F59E0B]">
            {t.footer.quote}
          </p>
        </div>

        <div className="lg:col-span-6 flex items-center justify-center p-6 sm:p-12 bg-[#070B0E]">
          <div className="w-full max-w-md space-y-8 rounded-3xl border border-white/10 bg-[#121B20] p-7 sm:p-10 shadow-2xl">
            <div>
              <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#10B981]">
                {t.auth.welcomeBack}
              </p>
              <h1 className="font-display mt-2 text-3xl font-bold text-[#F1F5F9] sm:text-4xl">
                {t.auth.signInTitle}
              </h1>
              <p className="mt-1.5 text-sm text-[#94A3B8]">{t.auth.signInDesc}</p>
            </div>

            <form onSubmit={handleSubmit(onSubmit)} className="space-y-5" noValidate>
              <FormField label={t.auth.emailLabel} error={errors.email?.message} required>
                <input
                  type="email"
                  {...register('email')}
                  className="w-full rounded-xl border border-white/15 bg-[#0D1418] px-4 py-3 text-sm text-[#F1F5F9] placeholder:text-[#94A3B8]/50 focus:border-[#10B981] focus:outline-none"
                  placeholder="citizen@example.in"
                />
              </FormField>

              <FormField label={t.auth.passwordLabel} error={errors.password?.message} required>
                <div className="relative">
                  <input
                    type={showPassword ? 'text' : 'password'}
                    {...register('password')}
                    className="w-full rounded-xl border border-white/15 bg-[#0D1418] px-4 py-3 pr-11 text-sm text-[#F1F5F9] focus:border-[#10B981] focus:outline-none"
                    placeholder="••••••••"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((v) => !v)}
                    className="absolute right-3 top-3 text-[#94A3B8] hover:text-[#10B981]"
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </FormField>

              <div className="flex items-center justify-between text-xs">
                <label className="inline-flex items-center gap-2 text-[#94A3B8] cursor-pointer">
                  <input
                    type="checkbox"
                    {...register('rememberMe')}
                    className="rounded border-white/20 accent-[#10B981]"
                  />
                  <span>{t.auth.rememberMe}</span>
                </label>
                <Link to="/forgot-password" className="font-semibold text-[#10B981] hover:underline">
                  {t.auth.forgotPassword}
                </Link>
              </div>

              <button
                type="submit"
                disabled={isSubmitting}
                className="flex w-full items-center justify-center gap-2 rounded-full bg-[#10B981] py-3.5 text-sm font-bold text-[#070B0E] hover:bg-[#34D399] disabled:opacity-60 transition-colors"
              >
                {isSubmitting ? t.auth.signingIn : t.auth.signInBtn}
                <ArrowRight className="h-4 w-4" />
              </button>
            </form>

            <p className="border-t border-white/10 pt-5 text-center text-xs text-[#94A3B8]">
              {t.auth.noAccount}{' '}
              <Link to="/register" className="font-bold text-[#10B981] hover:underline">
                {t.auth.createAccountLink}
              </Link>
            </p>
          </div>
        </div>
      </PageTransition>
    </div>
  );
}
