import { ExternalLink, HelpCircle } from 'lucide-react';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import { PageTransition } from '../components/animations/MotionPrimitives';
import { useLanguage } from '../context/LanguageContext';

const FAQS = [
  { q: 'Does JANSAARTHI-AI submit applications directly on government portals?', a: 'No. JANSAARTHI-AI prepares your documents, checks eligibility, and pre-fills drafts so you can verify and submit confidently on official .gov.in portals.' },
  { q: 'Which languages are supported?', a: 'English, Hindi (हिन्दी), and Telugu (తెలుగు) across the entire interface, document OCR, and AI assistant.' },
  { q: 'How are my uploaded documents protected?', a: 'Documents are stored in private Supabase Storage protected by Row-Level Security (RLS) so only your authenticated account can access them.' },
];

export default function ResourcesPage() {
  const { t } = useLanguage();
  return (
    <div className="min-h-screen flex flex-col bg-[#070B0E] text-[#F1F5F9]">
      <Navbar />
      <PageTransition className="flex-1 mx-auto w-full max-w-5xl px-4 py-16 sm:px-6 lg:px-8 space-y-10">
        <div className="space-y-3">
          <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#10B981]">
            {t.publicNav.resources}
          </p>
          <h1 className="font-display text-4xl font-bold text-[#F1F5F9] sm:text-5xl">
            Citizen Resources &amp; FAQ
          </h1>
        </div>

        <div className="space-y-4">
          {FAQS.map((item) => (
            <div key={item.q} className="rounded-2xl border border-white/10 bg-[#121B20] p-6">
              <div className="flex items-start gap-3">
                <HelpCircle className="h-5 w-5 text-[#10B981] shrink-0 mt-0.5" />
                <div>
                  <h2 className="font-heading text-lg font-bold text-[#F1F5F9]">{item.q}</h2>
                  <p className="mt-2 text-sm text-[#94A3B8]">{item.a}</p>
                </div>
              </div>
            </div>
          ))}
        </div>

        <div className="rounded-3xl border border-[#10B981]/30 bg-[#121B20] p-6 flex flex-wrap gap-4 items-center justify-between">
          <span className="text-sm font-semibold text-[#F1F5F9]">Official National Portals</span>
          <div className="flex flex-wrap gap-4 text-xs font-semibold text-[#10B981]">
            <a href="https://www.myscheme.gov.in/" target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 hover:underline">myScheme <ExternalLink className="h-3 w-3" /></a>
            <a href="https://www.digilocker.gov.in/" target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 hover:underline">DigiLocker <ExternalLink className="h-3 w-3" /></a>
            <a href="https://www.india.gov.in/" target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 hover:underline">India.gov.in <ExternalLink className="h-3 w-3" /></a>
          </div>
        </div>
      </PageTransition>
      <Footer />
    </div>
  );
}
