import { useState } from 'react';
import toast from 'react-hot-toast';
import { Mail, Send } from 'lucide-react';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import { PageTransition } from '../components/animations/MotionPrimitives';
import { useLanguage } from '../context/LanguageContext';

export default function ContactPage() {
  const { t } = useLanguage();
  const [sent, setSent] = useState(false);

  const handleSubmit = (e) => {
    e.preventDefault();
    setSent(true);
    toast.success('Message received by Citizen Support.');
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#070B0E] text-[#F1F5F9]">
      <Navbar />
      <PageTransition className="flex-1 mx-auto w-full max-w-4xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="space-y-3 mb-10">
          <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#10B981]">
            {t.publicNav.contact}
          </p>
          <h1 className="font-display text-4xl font-bold text-[#F1F5F9] sm:text-5xl">
            Citizen Support Desk
          </h1>
          <p className="text-sm text-[#94A3B8]">
            Questions about scheme records, document OCR, or accessibility? Reach our team.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="rounded-3xl border border-white/10 bg-[#121B20] p-8 space-y-5">
          <div className="grid gap-4 sm:grid-cols-2">
            <input type="text" required placeholder="Full Name" className="rounded-xl border border-white/15 bg-[#0D1418] px-4 py-3 text-sm text-[#F1F5F9] focus:border-[#10B981] focus:outline-none" />
            <input type="email" required placeholder="Email Address" className="rounded-xl border border-white/15 bg-[#0D1418] px-4 py-3 text-sm text-[#F1F5F9] focus:border-[#10B981] focus:outline-none" />
          </div>
          <textarea rows={4} required placeholder="How can we help?" className="w-full rounded-xl border border-white/15 bg-[#0D1418] px-4 py-3 text-sm text-[#F1F5F9] focus:border-[#10B981] focus:outline-none" />
          <button type="submit" className="inline-flex items-center gap-2 rounded-full bg-[#10B981] px-6 py-3 text-xs font-bold text-[#070B0E] hover:bg-[#34D399]">
            {sent ? <Mail className="h-4 w-4" /> : <Send className="h-4 w-4" />}
            {sent ? 'Message Sent' : 'Send Message'}
          </button>
        </form>
      </PageTransition>
      <Footer />
    </div>
  );
}
