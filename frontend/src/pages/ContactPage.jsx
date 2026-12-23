import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import toast from 'react-hot-toast';
import { Send } from 'lucide-react';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import FormField from '../components/FormField';
import { PageTransition } from '../components/animations/MotionPrimitives';

const contactSchema = z.object({
  name: z.string().min(2, 'Please enter your name'),
  email: z.string().email('Please enter a valid email'),
  subject: z.string().min(3, 'Please enter a subject'),
  message: z.string().min(10, 'Message should be at least 10 characters'),
});

export default function ContactPage() {
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm({ resolver: zodResolver(contactSchema) });

  const onSubmit = async () => {
    await new Promise((r) => setTimeout(r, 300));
    toast.success('Thank you! Your inquiry has been recorded.');
    reset();
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#F5F2E8]">
      <Navbar />
      <main className="flex-1">
        <PageTransition>
          <section className="bg-[#DCE3C8] border-b border-[#B7C5A5] py-16">
            <div className="mx-auto max-w-5xl px-4 sm:px-6 lg:px-8">
              <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#405B43]">
                Contact &amp; Support
              </p>
              <h1 className="font-heading mt-2 text-5xl font-extrabold uppercase text-[#293F30] sm:text-6xl">
                We Are Here to Help Citizens Navigate Clearly.
              </h1>
            </div>
          </section>

          <section className="mx-auto max-w-5xl px-4 py-14 sm:px-6 lg:px-8 grid gap-10 lg:grid-cols-12">
            <div className="lg:col-span-5 space-y-4">
              <h2 className="font-heading text-3xl font-bold text-[#293F30]">Get in Touch</h2>
              <p className="text-sm leading-relaxed text-[#30352F]">
                Have feedback on scheme listings, accessibility, or language support? Send us a note
                and our citizen-support team will review it.
              </p>
              <div className="rounded-2xl border border-[#B7C5A5] bg-[#E8EDDC]/70 p-5 text-xs space-y-2 text-[#293F30]">
                <p><span className="font-bold">Support Hours:</span> Mon–Sat, 9:00 AM – 6:00 PM IST</p>
                <p><span className="font-bold">Languages:</span> English, Hindi, Telugu</p>
              </div>
            </div>

            <form
              onSubmit={handleSubmit(onSubmit)}
              className="lg:col-span-7 rounded-3xl border border-[#B7C5A5] bg-[#E8EDDC]/55 p-6 sm:p-8 space-y-4"
              noValidate
            >
              <div className="grid gap-4 sm:grid-cols-2">
                <FormField label="Your Name" error={errors.name?.message} required>
                  <input
                    type="text"
                    {...register('name')}
                    className="w-full rounded-xl border border-[#B7C5A5] bg-white px-3.5 py-2.5 text-sm focus:border-[#405B43] focus:outline-none"
                  />
                </FormField>
                <FormField label="Email Address" error={errors.email?.message} required>
                  <input
                    type="email"
                    {...register('email')}
                    className="w-full rounded-xl border border-[#B7C5A5] bg-white px-3.5 py-2.5 text-sm focus:border-[#405B43] focus:outline-none"
                  />
                </FormField>
              </div>

              <FormField label="Subject" error={errors.subject?.message} required>
                <input
                  type="text"
                  {...register('subject')}
                  className="w-full rounded-xl border border-[#B7C5A5] bg-white px-3.5 py-2.5 text-sm focus:border-[#405B43] focus:outline-none"
                />
              </FormField>

              <FormField label="Message" error={errors.message?.message} required>
                <textarea
                  rows={4}
                  {...register('message')}
                  className="w-full rounded-xl border border-[#B7C5A5] bg-white px-3.5 py-2.5 text-sm focus:border-[#405B43] focus:outline-none"
                />
              </FormField>

              <button
                type="submit"
                disabled={isSubmitting}
                className="inline-flex items-center gap-2 rounded-full bg-[#405B43] px-6 py-3 text-sm font-semibold text-[#F5F2E8] hover:bg-[#293F30] disabled:opacity-60"
              >
                <Send className="h-4 w-4" />
                {isSubmitting ? 'Sending...' : 'Send Message'}
              </button>
            </form>
          </section>
        </PageTransition>
      </main>
      <Footer />
    </div>
  );
}
