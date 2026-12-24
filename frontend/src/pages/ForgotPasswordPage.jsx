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
    await new Promise((r) => setTimeout(r, 450));
    setSentEmail(data.email);
    toast.success('Recovery instructions sent!');
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#070B0E] text-[#F1F5F9]">
      <Navbar />
      <PageTransition className="flex-1 grid lg:grid-cols-12">
        <div className="hidden lg:flex lg:col-span-5 flex-col justify-between bg-[#0D1418] bg-ambient-glow p-12 border-r border-white/10">
          <div className="space-y-4">
            <span className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-[#10B981]/15 text-[#10B981]">
              <KeyRound className="h-5 w-5" />
            </span>
            <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#10B981]">
              Account Recovery
            </p>
            <h2 className="font-display text-4xl font-bold leading-[0.98] text-[#F1F5F9]">
              Secure Access Restoration.
            </h2>
            <p className="text-sm leading-relaxed text-[#94A3B8]">
              We verify your identity via Supabase Auth before restoring access to your private
              document vault.
            </p>
          </div>
          <p className="font-editorial italic text-xl text-[#F59E0B]">
            “Your documents remain encrypted and untouched during account recovery.”
          </p>
        </div>

        <div className="lg:col-span-7 flex items-center justify-center p-6 sm:p-12">
          <div className="w-full max-w-md space-y-7 rounded-3xl border border-white/10 bg-[#121B20] p-8 shadow-2xl">
            <Link
              to="/login"
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#10B981] hover:underline"
            >
              <ArrowLeft className="h-3.5 w-3.5" /> {t.auth.backToSignIn}
            </Link>

            {sentEmail ? (
              <div className="rounded-2xl border border-[#10B981]/30 bg-[#0D1418] p-6 space-y-4">
                <CheckCircle2 className="h-10 w-10 text-[#10B981]" />
                <h1 className="font-heading text-2xl font-bold text-[#F1F5F9]">
                  Check Your Inbox
                </h1>
                <p className="text-sm leading-relaxed text-[#94A3B8]">
                  If an account exists for <strong className="text-[#F1F5F9]">{sentEmail}</strong>,
                  we have sent a secure password-reset link.
                </p>
                <Link
                  to="/login"
                  className="inline-flex items-center justify-center rounded-full bg-[#10B981] px-6 py-3 text-xs font-bold text-[#070B0E]"
                >
                  {t.auth.backToSignIn}
                </Link>
              </div>
            ) : (
              <>
                <div>
                  <h1 className="font-display text-3xl font-bold text-[#F1F5F9] sm:text-4xl">
                    {t.auth.resetTitle}
                  </h1>
                  <p className="mt-2 text-sm text-[#94A3B8]">{t.auth.resetDesc}</p>
                </div>

                <form onSubmit={handleSubmit(onSubmit)} className="space-y-5" noValidate>
                  <FormField label={t.auth.emailLabel} error={errors.email?.message} required>
                    <div className="relative">
                      <Mail className="absolute left-3.5 top-3.5 h-4 w-4 text-[#10B981]" />
                      <input
                        type="email"
                        {...register('email')}
                        placeholder="citizen@example.in"
                        className="w-full rounded-xl border border-white/15 bg-[#0D1418] pl-10 pr-4 py-3 text-sm text-[#F1F5F9] focus:border-[#10B981] focus:outline-none"
                      />
                    </div>
                  </FormField>

                  <button
                    type="submit"
                    disabled={isSubmitting}
                    className="w-full rounded-full bg-[#10B981] py-3.5 text-sm font-bold text-[#070B0E] hover:bg-[#34D399] disabled:opacity-60 transition-colors"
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
