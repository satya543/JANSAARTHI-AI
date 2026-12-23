import { Link } from 'react-router-dom';
import {
  ShieldCheck,
  FileUp,
  Bot,
  CheckCircle2,
  ClipboardList,
  ArrowRight,
  Globe2,
  Landmark,
} from 'lucide-react';
import Navbar from '../components/Navbar';
import { useLanguage } from '../context/LanguageContext';

const FEATURES = [
  {
    icon: FileUp,
    title: 'Smart Document Vault',
    desc: 'Upload Aadhaar, Income, Caste, or Land records. AI extracts key fields automatically.',
  },
  {
    icon: CheckCircle2,
    title: 'Instant Eligibility Engine',
    desc: 'Answer a 60-second profile check to discover Central & State schemes you qualify for.',
  },
  {
    icon: Bot,
    title: 'Multilingual AI Assistant',
    desc: 'Ask questions in English, Hindi, or Telugu with verified .gov.in source citations.',
  },
  {
    icon: ClipboardList,
    title: 'Checklists & Smart Forms',
    desc: 'Generate personalized document checklists and pre-filled application drafts.',
  },
];

export default function LandingPage() {
  const { t } = useLanguage();

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      <Navbar />

      <main className="flex-1">
        {/* Hero */}
        <section className="relative overflow-hidden bg-navy-800 text-white">
          <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8 lg:py-24">
            <div className="grid gap-12 lg:grid-cols-12 lg:items-center">
              <div className="lg:col-span-7 space-y-6">
                <div className="inline-flex items-center gap-2 rounded-full border border-teal-400/30 bg-teal-500/10 px-3.5 py-1.5 text-xs font-semibold text-teal-300">
                  <Landmark className="h-3.5 w-3.5 text-saffron-500" />
                  <span>{t.hero.badge}</span>
                </div>
                <h1 className="text-3xl font-extrabold tracking-tight sm:text-5xl leading-tight">
                  {t.hero.title}
                </h1>
                <p className="max-w-2xl text-base text-slate-300 sm:text-lg leading-relaxed">
                  {t.hero.subtitle}
                </p>
                <div className="flex flex-wrap gap-3 pt-2">
                  <Link
                    to="/eligibility"
                    className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-6 py-3.5 text-sm font-bold text-white shadow-md hover:bg-teal-500 transition-colors"
                  >
                    {t.hero.ctaPrimary} <ArrowRight className="h-4 w-4" />
                  </Link>
                  <Link
                    to="/schemes"
                    className="inline-flex items-center gap-2 rounded-xl border border-white/25 bg-white/10 px-6 py-3.5 text-sm font-bold text-white hover:bg-white/20 transition-colors"
                  >
                    {t.hero.ctaSecondary}
                  </Link>
                </div>
                <div className="flex flex-wrap items-center gap-6 pt-4 text-xs text-slate-300">
                  <span className="flex items-center gap-1.5">
                    <ShieldCheck className="h-4 w-4 text-teal-400" /> Verified .gov.in Links
                  </span>
                  <span className="flex items-center gap-1.5">
                    <Globe2 className="h-4 w-4 text-saffron-500" /> English • हिन्दी • తెలుగు
                  </span>
                </div>
              </div>

              <div className="lg:col-span-5">
                <div className="rounded-3xl border border-white/15 bg-white/5 p-6 backdrop-blur-sm shadow-2xl space-y-4">
                  <div className="flex items-center justify-between border-b border-white/10 pb-3">
                    <span className="text-xs font-bold uppercase tracking-wider text-teal-300">
                      Live Citizen Readiness
                    </span>
                    <span className="rounded-full bg-emerald-500/20 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-300">
                      AI Verified
                    </span>
                  </div>
                  <div className="space-y-3">
                    <div className="rounded-2xl bg-white/10 p-4">
                      <p className="text-xs text-slate-300">Matched Welfare Scheme</p>
                      <p className="mt-1 text-base font-bold">PM-KISAN Samman Nidhi</p>
                      <p className="mt-1 text-xs text-teal-300">₹6,000 / year • 98% Eligibility Match</p>
                    </div>
                    <div className="rounded-2xl bg-white/10 p-4">
                      <p className="text-xs text-slate-300">Health Assurance</p>
                      <p className="mt-1 text-base font-bold">Ayushman Bharat (PM-JAY)</p>
                      <p className="mt-1 text-xs text-saffron-500 font-semibold">
                        ₹5,00,000 Cashless Family Cover
                      </p>
                    </div>
                  </div>
                  <Link
                    to="/register"
                    className="block w-full rounded-xl bg-saffron-600 py-3 text-center text-sm font-bold text-white hover:bg-saffron-500 transition-colors"
                  >
                    Create Free Citizen Account
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Features */}
        <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto">
            <h2 className="text-2xl font-extrabold text-navy-800 sm:text-3xl">
              Built for Transparent Citizen Services
            </h2>
            <p className="mt-2 text-sm text-slate-600">
              From document scanning to final portal submission, every step is guided and verifiable.
            </p>
          </div>
          <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {FEATURES.map((f) => {
              const Icon = f.icon;
              return (
                <div
                  key={f.title}
                  className="rounded-2xl border border-slate-200 bg-white p-6 shadow-2xs hover:shadow-md transition-all"
                >
                  <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="mt-4 text-base font-bold text-slate-900">{f.title}</h3>
                  <p className="mt-2 text-xs leading-relaxed text-slate-600">{f.desc}</p>
                </div>
              );
            })}
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-200 bg-white py-6 text-center text-xs text-slate-500">
        JANSAARTHI-AI • Citizen Document &amp; Welfare Scheme Assistant • Always verify on official{' '}
        <span className="font-mono">.gov.in</span> portals.
      </footer>
    </div>
  );
}
