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
    <div className="min-h-screen flex flex-col bg-[radial-gradient(ellipse_at_78%_4%,rgba(175,203,243,.26),transparent_38%),linear-gradient(135deg,#F8FBFF_0%,#EDF3FC_55%,#F5F9FF_100%)] text-[#172B4D]">
      <Navbar />
      <PageTransition className="flex-1 mx-auto w-full max-w-4xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="space-y-3 mb-10">
          <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#4777B5]">
            {t.publicNav.contact}
          </p>
          <h1 className="font-display text-4xl font-bold text-[#172B4D] sm:text-5xl">
            Citizen Support Desk
          </h1>
          <p className="text-sm text-[#526684]">
            Questions about scheme records, document OCR, or accessibility? Reach our team.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5 rounded-3xl border border-[#D4E0F0] bg-white/90 p-8 shadow-[0_22px_55px_-42px_rgba(35,62,103,.35)]">
          <div className="grid gap-4 sm:grid-cols-2">
            <input type="text" required placeholder="Full Name" className="rounded-xl border border-[#C9D8EC] bg-[#F7FAFF] px-4 py-3 text-sm text-[#17243A] placeholder:text-[#6B7F9C] focus:border-[#547EB6] focus:bg-white focus:outline-none" />
            <input type="email" required placeholder="Email Address" className="rounded-xl border border-[#C9D8EC] bg-[#F7FAFF] px-4 py-3 text-sm text-[#17243A] placeholder:text-[#6B7F9C] focus:border-[#547EB6] focus:bg-white focus:outline-none" />
          </div>
          <textarea rows={4} required placeholder="How can we help?" className="w-full rounded-xl border border-[#C9D8EC] bg-[#F7FAFF] px-4 py-3 text-sm text-[#17243A] placeholder:text-[#6B7F9C] focus:border-[#547EB6] focus:bg-white focus:outline-none" />
          <button type="submit" className="inline-flex items-center gap-2 rounded-full bg-[#203A66] px-6 py-3 text-xs font-bold text-white hover:bg-[#315995]">
            {sent ? <Mail className="h-4 w-4" /> : <Send className="h-4 w-4" />}
            {sent ? 'Message Sent' : 'Send Message'}
          </button>
        </form>
      </PageTransition>
      <Footer />
    </div>
  );
}
