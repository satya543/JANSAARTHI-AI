import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Link } from 'react-router-dom';
import toast from 'react-hot-toast';
import { ArrowLeft, CheckCircle2, KeyRound, Mail } from 'lucide-react';
import Navbar from '../components/Navbar';
import FormField from '../components/FormField';
import { PageTransition } from '../components/animations/MotionPrimitives';

const recoverySchema = z.object({
  email: z.string().email('Enter the email address registered with your Citizen Vault'),
});

export default function ForgotPasswordPage() {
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
    <div className="min-h-screen flex flex-col bg-[#F5F2E8]">
      <Navbar />
      <PageTransition className="flex-1 grid lg:grid-cols-12">
        <div className="hidden lg:flex lg:col-span-5 flex-col justify-between bg-[#293F30] p-12 text-[#F5F2E8]">
          <div className="space-y-4">
            <span className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-[#405B43] text-[#DCE3C8]">
              <KeyRound className="h-5 w-5" />
            </span>
            <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#B7C5A5]">
              Account Recovery
            </p>
            <h2 className="font-display text-4xl uppercase leading-[0.95] text-[#F5F2E8]">
              Secure Access Restoration.
            </h2>
            <p className="text-sm leading-relaxed text-[#DCE3C8]/85">
              We verify your identity via Supabase Auth before restoring access to your private
              document vault.
            </p>
          </div>
          <p className="font-editorial italic text-lg text-[#B7C5A5]">
            “Your documents remain encrypted and untouched during account recovery.”
          </p>
        </div>

        <div className="lg:col-span-7 flex items-center justify-center p-6 sm:p-12">
          <div className="w-full max-w-md space-y-7">
            <Link
              to="/login"
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#405B43] hover:text-[#293F30]"
            >
              <ArrowLeft className="h-3.5 w-3.5" /> Back to Sign In
            </Link>

            {sentEmail ? (
              <div className="rounded-3xl border border-[#B7C5A5] bg-[#E8EDDC] p-8 space-y-4">
                <CheckCircle2 className="h-10 w-10 text-[#405B43]" />
                <h1 className="font-heading text-3xl font-bold uppercase text-[#293F30]">
                  Check Your Inbox
                </h1>
                <p className="text-sm leading-relaxed text-[#30352F]">
                  If an account exists for <strong className="text-[#293F30]">{sentEmail}</strong>,
                  we have sent a secure password-reset link. The link expires in 30 minutes.
                </p>
                <Link
                  to="/login"
                  className="inline-flex items-center justify-center rounded-full bg-[#293F30] px-6 py-3 text-xs font-semibold text-[#F5F2E8] hover:bg-[#405B43]"
                >
                  Return to Sign In
                </Link>
              </div>
            ) : (
              <>
                <div>
                  <h1 className="font-display text-3xl uppercase text-[#293F30] sm:text-4xl">
                    Reset Password
                  </h1>
                  <p className="mt-2 text-sm text-[#30352F]/80">
                    Enter your registered email address and we will send a recovery link.
                  </p>
                </div>

                <form onSubmit={handleSubmit(onSubmit)} className="space-y-5" noValidate>
                  <FormField label="Registered Email" error={errors.email?.message} required>
                    <div className="relative">
                      <Mail className="absolute left-3.5 top-3.5 h-4 w-4 text-[#405B43]" />
                      <input
                        type="email"
                        {...register('email')}
                        placeholder="citizen@example.in"
                        className="w-full rounded-xl border border-[#B7C5A5] bg-[#E8EDDC]/45 pl-10 pr-4 py-3 text-sm text-[#293F30] focus:border-[#405B43] focus:outline-none"
                      />
                    </div>
                  </FormField>

                  <button
                    type="submit"
                    disabled={isSubmitting}
                    className="w-full rounded-full bg-[#293F30] py-3.5 text-sm font-semibold text-[#F5F2E8] hover:bg-[#405B43] disabled:opacity-60 transition-colors"
                  >
                    {isSubmitting ? 'Sending Recovery Link...' : 'Send Recovery Link'}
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
