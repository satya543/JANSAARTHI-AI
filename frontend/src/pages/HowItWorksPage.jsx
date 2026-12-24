import { Link } from 'react-router-dom';
import { ArrowRight, CheckCircle2, FileUp, Bot, Compass, ClipboardCheck } from 'lucide-react';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import { PageTransition } from '../components/animations/MotionPrimitives';
import { useLanguage } from '../context/LanguageContext';

const STEPS = [
  { num: '01', icon: Compass, title: 'Discover Schemes', desc: 'Search 10,493+ Central and State welfare schemes filtered by state, sector, and audience.' },
  { num: '02', icon: CheckCircle2, title: 'Verify Eligibility', desc: 'Run transparent rule-based eligibility checks before spending time on paperwork.' },
  { num: '03', icon: FileUp, title: 'Upload to Citizen Vault', desc: 'Scan Aadhaar, Income, Caste, or Land certificates with multilingual Tesseract OCR.' },
  { num: '04', icon: ClipboardCheck, title: 'Generate Checklist & Draft', desc: 'Cross-check required documents and pre-fill application details cleanly.' },
  { num: '05', icon: Bot, title: 'Verify on .gov.in Portal', desc: 'Confirm every detail with AI citations and submit directly on the official government portal.' },
];

export default function HowItWorksPage() {
  const { t } = useLanguage();
  return (
    <div className="min-h-screen flex flex-col bg-[#070B0E] text-[#F1F5F9]">
      <Navbar />
      <PageTransition className="flex-1 mx-auto w-full max-w-6xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="max-w-2xl space-y-4 mb-12">
          <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#10B981]">
            {t.home.journeyEyebrow}
          </p>
          <h1 className="font-display text-4xl font-bold text-[#F1F5F9] sm:text-5xl">
            A Calm, Structured Path Through Public Services
          </h1>
          <p className="text-sm leading-relaxed text-[#94A3B8]">{t.home.journeyDesc}</p>
        </div>

        <div className="space-y-4">
          {STEPS.map((step) => {
            const Icon = step.icon;
            return (
              <div
                key={step.num}
                className="flex flex-col sm:flex-row sm:items-center gap-5 rounded-3xl border border-white/10 bg-[#121B20] p-6 sm:p-8"
              >
                <div className="flex items-center gap-4 shrink-0">
                  <span className="font-display text-3xl font-bold text-[#10B981]">{step.num}</span>
                  <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#10B981]/15 text-[#10B981]">
                    <Icon className="h-5 w-5" />
                  </span>
                </div>
                <div>
                  <h2 className="font-heading text-xl font-bold text-[#F1F5F9]">{step.title}</h2>
                  <p className="mt-1 text-sm text-[#94A3B8]">{step.desc}</p>
                </div>
              </div>
            );
          })}
        </div>

        <div className="mt-10 flex flex-wrap gap-3">
          <Link
            to="/schemes"
            className="inline-flex items-center gap-2 rounded-full bg-[#10B981] px-6 py-3 text-xs font-bold text-[#070B0E]"
          >
            {t.hero.ctaPrimary} <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </PageTransition>
      <Footer />
    </div>
  );
}
