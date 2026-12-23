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
import { PageTransition } from '../components/animations/MotionPrimitives';
import authEditorialImg from '../assets/auth-editorial.jpg';

const loginSchema = z.object({
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(6, 'Password must be at least 6 characters'),
  rememberMe: z.boolean().optional(),
});

export default function LoginPage() {
  const { login } = useAuth();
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
    <div className="min-h-screen flex flex-col bg-[#F5F2E8]">
      <Navbar />
      <PageTransition className="flex-1 grid lg:grid-cols-12">
        {/* Left Editorial Visual Composition */}
        <div className="relative hidden lg:flex lg:col-span-6 flex-col justify-between bg-[#DCE3C8] p-12 border-r border-[#B7C5A5]">
          <div className="space-y-3">
            <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#405B43]">
              Citizen Portal Access
            </p>
            <h2 className="font-heading text-5xl font-extrabold uppercase leading-[0.95] text-[#293F30]">
              Your Documents.
              <br />
              Your Schemes.
              <br />
              One Calm Space.
            </h2>
          </div>

          <div className="my-8 overflow-hidden rounded-[2rem] border border-[#B7C5A5] bg-[#F5F2E8] p-2.5 shadow-lg">
            <img
              src={authEditorialImg}
              alt="Minimalist sunlit citizen workspace"
              className="h-80 w-full rounded-[1.5rem] object-cover"
            />
          </div>

          <p className="font-editorial italic text-lg text-[#293F30]">
            “Designed for clarity, privacy, and confident public-service navigation.”
          </p>
        </div>

        {/* Right Editorial Sign-In Form */}
        <div className="lg:col-span-6 flex items-center justify-center p-6 sm:p-12 bg-[#F5F2E8]">
          <div className="w-full max-w-md space-y-8">
            <div>
              <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#405B43]">
                Welcome Back
              </p>
              <h1 className="font-heading mt-2 text-4xl font-extrabold uppercase text-[#293F30]">
                Citizen Sign In
              </h1>
              <p className="mt-1.5 text-sm text-[#30352F]/80">
                Access your Citizen Vault, eligibility results, and application tracker.
              </p>
            </div>

            <form onSubmit={handleSubmit(onSubmit)} className="space-y-5" noValidate>
              <FormField label="Email Address" error={errors.email?.message} required>
                <input
                  type="email"
                  {...register('email')}
                  className="w-full rounded-xl border border-[#B7C5A5] bg-white px-4 py-3 text-sm text-[#293F30] transition-all focus:border-[#405B43] focus:outline-none"
                  placeholder="citizen@example.in"
                />
              </FormField>

              <FormField label="Password" error={errors.password?.message} required>
                <div className="relative">
                  <input
                    type={showPassword ? 'text' : 'password'}
                    {...register('password')}
                    className="w-full rounded-xl border border-[#B7C5A5] bg-white px-4 py-3 pr-11 text-sm text-[#293F30] transition-all focus:border-[#405B43] focus:outline-none"
                    placeholder="••••••••"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((v) => !v)}
                    className="absolute right-3 top-3 text-[#405B43] hover:text-[#293F30]"
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </FormField>

              <div className="flex items-center justify-between text-xs">
                <label className="inline-flex items-center gap-2 text-[#30352F] cursor-pointer">
                  <input
                    type="checkbox"
                    {...register('rememberMe')}
                    className="rounded border-[#B7C5A5] accent-[#405B43]"
                  />
                  <span>Remember me</span>
                </label>
                <button
                  type="button"
                  onClick={() =>
                    toast('Password reset instructions can be configured with backend auth.')
                  }
                  className="font-semibold text-[#405B43] hover:underline"
                >
                  Forgot password?
                </button>
              </div>

              <button
                type="submit"
                disabled={isSubmitting}
                className="flex w-full items-center justify-center gap-2 rounded-full bg-[#405B43] py-3.5 text-sm font-semibold text-[#F5F2E8] hover:bg-[#293F30] disabled:opacity-60 transition-colors"
              >
                {isSubmitting ? 'Signing in...' : 'Sign In'}
                <ArrowRight className="h-4 w-4" />
              </button>
            </form>

            <p className="border-t border-[#D8D0BD] pt-5 text-center text-xs text-[#30352F]">
              New to JANSAARTHI-AI?{' '}
              <Link to="/register" className="font-bold text-[#405B43] hover:underline">
                Create a citizen account
              </Link>
            </p>
          </div>
        </div>
      </PageTransition>
    </div>
  );
}
