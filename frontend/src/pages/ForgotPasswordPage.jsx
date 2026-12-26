import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Link } from 'react-router-dom';
import toast from 'react-hot-toast';
import { ArrowLeft, CheckCircle2, KeyRound, Mail } from 'lucide-react';
import Navbar from '../components/Navbar';
import FormField from '../components/FormField';
import { useLanguage } from '../context/LanguageContext';
import { PageTransition } from '../components/animations/MotionPrimitives';
import { apiClient, USE_MOCK_API } from '../services/api';

const recoverySchema = z.object({
  email: z.string().email('Enter the email address registered with your Citizen Vault'),
});

export default function ForgotPasswordPage() {
  const { t } = useLanguage();
  const [sentEmail, setSentEmail] = useState('');
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(recoverySchema),
  });

  const onSubmit = async (data) => {
    try {
      if (!USE_MOCK_API) {
        await apiClient.post('/auth/forgot-password', { email: data.email.trim() });
      }
      setSentEmail(data.email.trim());
      toast.success('If eligible, a 6-digit recovery code has been sent.');
    } catch (err) {
      toast.error(err.message || 'Unable to process password recovery request.');
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#F8F6EF] text-[#202C28]">
      <Navbar />
      <PageTransition className="flex-1 grid lg:grid-cols-12">
        <div className="hidden lg:flex lg:col-span-5 flex-col justify-between bg-[#173B32] p-12 text-[#F8F6EF]">
          <div className="space-y-4">
            <span className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-[#245B4A] text-[#B99B5C]">
              <KeyRound className="h-5 w-5" />
            </span>
            <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#B99B5C]">
              Account Recovery
            </p>
            <h2 className="font-display text-4xl leading-[1.06]">
              Secure Access Restoration.
            </h2>
            <p className="text-sm leading-relaxed text-[#E2EBDD]/85">
              We verify your identity via a single-use 6-digit verification code before restoring
              access to your private document vault.
            </p>
          </div>
          <p className="font-editorial italic text-xl text-[#B99B5C]">
            “Your documents remain encrypted and untouched during account recovery.”
          </p>
        </div>

        <div className="lg:col-span-7 flex items-center justify-center p-6 sm:p-12">
          <div className="w-full max-w-md space-y-7 rounded-3xl border border-[#173B32]/14 bg-white p-8 shadow-sm">
            <Link
              to="/login"
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#245B4A] hover:underline"
            >
              <ArrowLeft className="h-3.5 w-3.5" /> {t.auth.backToSignIn}
            </Link>

            {sentEmail ? (
              <div className="rounded-2xl border border-[#278567]/30 bg-[#E2EBDD]/50 p-6 space-y-4">
                <CheckCircle2 className="h-10 w-10 text-[#245B4A]" />
                <h1 className="font-display text-2xl text-[#173B32]">Check Your Inbox</h1>
                <p className="text-sm leading-relaxed text-[#52605B]">
                  If an account exists for <strong className="text-[#173B32]">{sentEmail}</strong>,
                  we have sent a 6-digit password reset code.
                </p>
                <Link
                  to="/login"
                  className="inline-flex items-center justify-center rounded-full bg-[#173B32] px-6 py-3 text-xs font-semibold text-[#F8F6EF]"
                >
                  {t.auth.backToSignIn}
                </Link>
              </div>
            ) : (
              <>
                <div>
                  <h1 className="font-display text-3xl text-[#173B32] sm:text-4xl">
                    {t.auth.resetTitle}
                  </h1>
                  <p className="mt-2 text-sm text-[#52605B]">{t.auth.resetDesc}</p>
                </div>

                <form onSubmit={handleSubmit(onSubmit)} className="space-y-5" noValidate>
                  <FormField label={t.auth.emailLabel} error={errors.email?.message} required>
                    <div className="relative">
                      <Mail className="absolute left-3.5 top-3.5 h-4 w-4 text-[#245B4A]" />
                      <input
                        type="email"
                        autoComplete="email"
                        {...register('email')}
                        placeholder="citizen@example.in"
                        className="w-full rounded-xl border border-[#173B32]/20 bg-[#F8F6EF] pl-10 pr-4 py-3 text-sm text-[#202C28] focus:border-[#173B32] focus:bg-white focus:outline-none"
                      />
                    </div>
                  </FormField>

                  <button
                    type="submit"
                    disabled={isSubmitting}
                    className="w-full rounded-full bg-[#173B32] py-3.5 text-sm font-semibold text-[#F8F6EF] hover:bg-[#245B4A] disabled:opacity-60 transition-colors"
                  >
                    {isSubmitting ? 'Sending...' : t.auth.sendRecovery}
                  </button>
                </form>
              </>
            )}
          </div>
        </div>
      </PageTransition>
    </div>
  );
}
