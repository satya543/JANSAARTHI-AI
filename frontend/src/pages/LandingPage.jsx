import { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { motion, useScroll, useTransform } from 'framer-motion';
import {
  ArrowRight,
  Bot,
  CheckCircle2,
  ChevronDown,
  Compass,
  FileCheck2,
  FileLock2,
  FileSpreadsheet,
  Languages,
  Lock,
  Mic,
  ScanText,
  Scale,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import { useLanguage } from '../context/LanguageContext';
import { useAuth } from '../context/AuthContext';

const MARQUEE_FEATURES = [
  { icon: ScanText, label: 'Tesseract OCR (EN / HI / TE)', badge: 'Document AI' },
  { icon: Compass, label: '10,494+ Welfare Schemes', badge: 'Central & State' },
  { icon: Scale, label: 'Deterministic Eligibility Engine', badge: 'Rule Verified' },
  { icon: FileSpreadsheet, label: 'Smart Form Field Mapping', badge: 'Zero Guesswork' },
  { icon: Mic, label: 'Multilingual Voice Assistant', badge: 'Speech + TTS' },
  { icon: Lock, label: 'Private RLS Document Vault', badge: 'Encrypted Storage' },
  { icon: ShieldCheck, label: 'Mandatory 6-Digit Email OTP', badge: 'Zero-Trust Auth' },
  { icon: Bot, label: 'Hybrid RAG with Citations', badge: 'Source Grounded' },
];

const HOW_IT_WORKS_STEPS = [
  {
    step: '01',
    title: 'Verify Identity via 6-Digit Email OTP',
    desc: 'Register and sign in with Supabase Auth + mandatory six-digit email verification.',
    accent: 'bg-[#245B9B]/15 text-[#245B9B]',
  },
  {
    step: '02',
    title: 'Upload & Extract Official Documents',
    desc: 'Store Aadhaar, Income, or Caste certificates in private storage and run OCR field extraction.',
    accent: 'bg-[#176B52]/15 text-[#176B52]',
  },
  {
    step: '03',
    title: 'Discover Eligible Schemes & Scholarships',
    desc: 'Match against 10,494+ central and state schemes with transparent eligibility reasons.',
    accent: 'bg-[#10243A]/10 text-[#10243A]',
  },
  {
    step: '04',
    title: 'Generate Pre-Filled Application Drafts',
    desc: 'Review mapped fields, approve every value, and submit on the official .gov.in portal.',
    accent: 'bg-[#A9DCC7]/50 text-[#10243A]',
  },
];

const LANG_PREVIEWS = {
  en: {
    label: 'English',
    sampleQ: 'Am I eligible for PM-KISAN support?',
    sampleA:
      'PM-KISAN provides ₹6,000 per year in three ₹2,000 installments to eligible landholding farmer families. Verify land records on pmkisan.gov.in.',
  },
  hi: {
    label: 'हिन्दी',
    sampleQ: 'क्या मैं पीएम-किसान योजना के लिए पात्र हूँ?',
    sampleA:
      'पीएम-किसान योजना के अंतर्गत पात्र किसान परिवारों को ₹6,000 प्रति वर्ष तीन किस्तों में प्रदान किए जाते हैं। आधिकारिक पोर्टल पर विवरण सत्यापित करें।',
  },
  te: {
    label: 'తెలుగు',
    sampleQ: 'పీఎం-కిసాన్ పథకానికి నేను అర్హుడినా?',
    sampleA:
      'పీఎం-కిసాన్ పథకం కింద అర్హులైన రైతు కుటుంబాలకు సంవత్సరానికి ₹6,000 మూడు విడతల్లో అందుతుంది. అధికారిక పోర్టల్‌లో వివరాలు నిర్ధారించుకోండి.',
  },
};

const FAQS = [
  {
    q: 'Does JANSAARTHI-AI submit government applications automatically?',
    a: 'No. JANSAARTHI-AI prepares verified checklists, maps your uploaded documents with field references, and exports structured drafts. You always review and submit on the official .gov.in portal.',
  },
  {
    q: 'How is my personal document privacy protected?',
    a: 'Documents are stored in private Supabase Storage isolated by Row Level Security (RLS). Uploaded text is treated strictly as untrusted data, never as AI instructions, and PII is redacted from logs.',
  },
  {
    q: 'Which languages are supported for voice and AI answers?',
    a: 'English, Hindi (हिन्दी), and Telugu (తెలుగు) are supported across the UI, OCR extraction, hybrid RAG retrieval, and voice assistant.',
  },
  {
    q: 'Why is 6-digit Email OTP verification required on every sign-in?',
    a: 'Mandatory Email OTP ensures every citizen vault session is verified by the email owner, paired with single-use hashed OTPs and strict rate limiting.',
  },
];

export default function LandingPage() {
  const { t } = useLanguage();
  const { isAuthenticated } = useAuth();
  const [openFaq, setOpenFaq] = useState(0);
  const [previewLang, setPreviewLang] = useState('en');
  const heroRef = useRef(null);
  const { scrollYProgress } = useScroll({
    target: heroRef,
    offset: ['start start', 'end start'],
  });
  const cardParallaxY = useTransform(scrollYProgress, [0, 1], [0, -32]);

  return (
    <div className="min-h-screen flex flex-col bg-[#F5F9FC] text-[#10243A]">
      <Navbar />

      <main className="flex-1 overflow-x-hidden">
        {/* 1. Hero Section: Deep Navy + Royal Blue + Mint Civic AI Visual */}
        <section
          ref={heroRef}
          className="relative border-b border-[#10243A]/10 bg-gradient-to-b from-[#10243A] via-[#132E4B] to-[#1A436E] text-[#F5F9FC]"
        >
          <div className="pointer-events-none absolute inset-0 opacity-20 bg-[radial-gradient(circle_at_20%_20%,#A9DCC7_0%,transparent_42%),radial-gradient(circle_at_85%_30%,#245B9B_0%,transparent_45%)]" />

          <div className="relative mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8 lg:py-22">
            <div className="grid items-center gap-12 lg:grid-cols-12">
              <motion.div
                initial={{ opacity: 0, y: 18 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.55 }}
                className="lg:col-span-6 space-y-6"
              >
                <div className="inline-flex items-center gap-2 rounded-full border border-[#A9DCC7]/40 bg-[#176B52]/30 px-4 py-1.5 font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-[#A9DCC7]">
                  <span className="h-2 w-2 rounded-full bg-[#A9DCC7] animate-pulse" />
                  <span>JANSAARTHI-AI • EN / HI / TE Civic Intelligence</span>
                </div>

                <h1 className="font-display text-4xl sm:text-5xl lg:text-[3.5rem] leading-[1.06] text-white">
                  <span>{t.hero.line1}</span> <br />
                  <span className="italic text-[#A9DCC7]">{t.hero.line2}</span>
                </h1>

                <p className="max-w-xl text-base leading-relaxed text-[#D7E6F5]">
                  {t.hero.subtitle}
                </p>

                <div className="flex flex-wrap items-center gap-3 pt-1">
                  {isAuthenticated ? (
                    <Link
                      to="/dashboard"
                      className="inline-flex items-center gap-2 rounded-full bg-[#A9DCC7] px-7 py-3.5 text-sm font-bold text-[#10243A] hover:bg-white transition-colors shadow-lg"
                    >
                      <span>Open Citizen Workspace</span>
                      <ArrowRight className="h-4 w-4" />
                    </Link>
                  ) : (
                    <>
                      <Link
                        to="/register"
                        className="inline-flex items-center gap-2 rounded-full bg-[#A9DCC7] px-7 py-3.5 text-sm font-bold text-[#10243A] hover:bg-white transition-colors shadow-lg"
                      >
                        <span>Register with Email OTP</span>
                        <ArrowRight className="h-4 w-4" />
                      </Link>
                      <Link
                        to="/login"
                        className="inline-flex items-center gap-2 rounded-full border border-white/25 bg-white/10 px-7 py-3.5 text-sm font-semibold text-white hover:bg-white/20 transition-colors"
                      >
                        <span>Citizen Sign In</span>
                      </Link>
                    </>
                  )}
                </div>

                <div className="grid grid-cols-3 gap-4 border-t border-white/15 pt-6 max-w-lg">
                  <div>
                    <p className="font-display text-2xl font-bold text-white">10,494+</p>
                    <p className="text-xs text-[#A9DCC7]">Indexed Schemes</p>
                  </div>
                  <div>
                    <p className="font-display text-2xl font-bold text-white">3</p>
                    <p className="text-xs text-[#A9DCC7]">Languages (EN/HI/TE)</p>
                  </div>
                  <div>
                    <p className="font-display text-2xl font-bold text-white">6-Digit</p>
                    <p className="text-xs text-[#A9DCC7]">Mandatory Email OTP</p>
                  </div>
                </div>
              </motion.div>

              {/* Distinctive AI Pipeline Visual with Subtle Parallax */}
              <motion.div
                style={{ y: cardParallaxY }}
                initial={{ opacity: 0, scale: 0.97 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.6, delay: 0.1 }}
                className="lg:col-span-6"
              >
                <div className="rounded-3xl border border-[#A9DCC7]/25 bg-[#0B1929]/85 p-6 shadow-2xl backdrop-blur-md">
                  <div className="flex items-center justify-between border-b border-white/10 pb-4">
                    <div className="flex items-center gap-2.5">
                      <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#245B9B] text-white">
                        <Sparkles className="h-4 w-4 text-[#A9DCC7]" />
                      </span>
                      <div>
                        <p className="text-xs font-bold uppercase tracking-[0.14em] text-[#A9DCC7]">
                          Live Citizen AI Pipeline
                        </p>
                        <p className="text-[11px] text-[#D7E6F5]/80">
                          Private Storage → Tesseract OCR → Eligibility Match
                        </p>
                      </div>
                    </div>
                    <span className="rounded-full bg-[#176B52] px-3 py-1 text-[10px] font-bold uppercase tracking-wider text-white">
                      RLS Verified
                    </span>
                  </div>

                  <div className="mt-5 space-y-3">
                    <div className="flex items-center justify-between rounded-2xl border border-white/10 bg-white/5 px-4 py-3">
                      <div className="flex items-center gap-3">
                        <FileLock2 className="h-5 w-5 text-[#A9DCC7]" />
                        <div>
                          <p className="text-xs font-semibold text-white">Income_Certificate_2026.pdf</p>
                          <p className="text-[11px] text-[#D7E6F5]/70">Private Bucket • AES-256</p>
                        </div>
                      </div>
                      <span className="rounded-full bg-[#245B9B]/40 px-2.5 py-0.5 text-[10px] font-semibold text-[#A9DCC7]">
                        Secured
                      </span>
                    </div>

                    <div className="rounded-2xl border border-[#A9DCC7]/25 bg-[#176B52]/20 p-4">
                      <p className="text-[10px] font-bold uppercase tracking-[0.15em] text-[#A9DCC7]">
                        Extracted Structured Fields
                      </p>
                      <div className="mt-2.5 grid grid-cols-2 gap-2.5 text-xs">
                        <div className="rounded-xl bg-[#0B1929]/70 px-3 py-2">
                          <span className="block text-[10px] text-[#D7E6F5]/70">Annual Income</span>
                          <span className="font-semibold text-white">₹1,20,000</span>
                        </div>
                        <div className="rounded-xl bg-[#0B1929]/70 px-3 py-2">
                          <span className="block text-[10px] text-[#D7E6F5]/70">State / District</span>
                          <span className="font-semibold text-white">Andhra Pradesh</span>
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center justify-between rounded-2xl border border-white/10 bg-white/5 px-4 py-3">
                      <div className="flex items-center gap-3">
                        <CheckCircle2 className="h-5 w-5 text-[#A9DCC7]" />
                        <div>
                          <p className="text-xs font-semibold text-white">3 Eligible Welfare Schemes Matched</p>
                          <p className="text-[11px] text-[#D7E6F5]/70">Pre-filled Form Draft Ready for Review</p>
                        </div>
                      </div>
                      <span className="text-xs font-bold text-[#A9DCC7]">98% Match</span>
                    </div>
                  </div>
                </div>
              </motion.div>
            </div>
          </div>
        </section>

        {/* 2. Infinite Horizontal Feature Marquee */}
        <section className="border-b border-[#10243A]/10 bg-white py-5 marquee-container overflow-hidden">
          <div className="animate-marquee flex items-center gap-4">
            {[...MARQUEE_FEATURES, ...MARQUEE_FEATURES].map((feat, idx) => {
              const Icon = feat.icon;
              return (
                <div
                  key={`${feat.label}-${idx}`}
                  className="inline-flex shrink-0 items-center gap-3 rounded-full border border-[#10243A]/12 bg-[#F5F9FC] px-4 py-2 shadow-xs"
                >
                  <Icon className="h-4 w-4 text-[#245B9B]" />
                  <span className="text-xs font-semibold text-[#10243A]">{feat.label}</span>
                  <span className="rounded-full bg-[#176B52]/12 px-2 py-0.5 text-[10px] font-bold text-[#176B52]">
                    {feat.badge}
                  </span>
                </div>
              );
            })}
          </div>
        </section>

        {/* 3. How It Works (Scroll Reveal) */}
        <section className="py-16 sm:py-20 bg-[#F5F9FC]">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <motion.div
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.2 }}
              className="max-w-2xl"
            >
              <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#245B9B]">
                Citizen Workflow
              </p>
              <h2 className="font-display mt-2 text-3xl sm:text-4xl text-[#10243A]">
                How JANSAARTHI-AI Works
              </h2>
              <p className="mt-2 text-sm text-[#4B5E73]">
                Four structured steps from verified sign-in to official portal readiness.
              </p>
            </motion.div>

            <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
              {HOW_IT_WORKS_STEPS.map((item, idx) => (
                <motion.div
                  key={item.step}
                  initial={{ opacity: 0, y: 18 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, amount: 0.2 }}
                  transition={{ delay: idx * 0.08 }}
                  className="rounded-3xl border border-[#10243A]/10 bg-white p-6 shadow-xs hover:border-[#245B9B]/40 transition-colors"
                >
                  <span className={`inline-flex rounded-full px-3 py-1 font-mono text-xs font-bold ${item.accent}`}>
                    STEP {item.step}
                  </span>
                  <h3 className="mt-4 text-base font-bold text-[#10243A]">{item.title}</h3>
                  <p className="mt-2 text-xs leading-relaxed text-[#4B5E73]">{item.desc}</p>
                </motion.div>
              ))}
            </div>
          </div>
        </section>

        {/* 4. Document Intelligence & Scheme Discovery Split Showcase */}
        <section className="border-y border-[#10243A]/10 bg-white py-16 sm:py-20">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 grid gap-10 lg:grid-cols-12 items-start">
            <motion.div
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              className="lg:col-span-6 space-y-6"
            >
              <div className="rounded-3xl border border-[#10243A]/12 bg-[#F5F9FC] p-6 sm:p-8">
                <div className="inline-flex items-center gap-2 rounded-full bg-[#176B52]/12 px-3 py-1 text-[11px] font-bold uppercase tracking-[0.14em] text-[#176B52]">
                  <ScanText className="h-3.5 w-3.5" /> Document Intelligence
                </div>
                <h3 className="font-display mt-3 text-2xl text-[#10243A]">
                  Private Vault + Multilingual OCR
                </h3>
                <p className="mt-2 text-sm text-[#4B5E73]">
                  Upload PDF, JPG, or PNG certificates up to 10 MB. Files are stored in a private Supabase bucket
                  and processed by Tesseract OCR across English, Hindi, and Telugu.
                </p>
                <div className="mt-5 grid grid-cols-2 gap-3 text-xs">
                  <div className="rounded-2xl bg-white p-3.5 border border-[#10243A]/10">
                    <FileCheck2 className="h-4 w-4 text-[#176B52] mb-1.5" />
                    <p className="font-bold text-[#10243A]">Original File Preserved</p>
                    <p className="text-[#4B5E73]">Retry OCR anytime from Document History.</p>
                  </div>
                  <div className="rounded-2xl bg-white p-3.5 border border-[#10243A]/10">
                    <Lock className="h-4 w-4 text-[#245B9B] mb-1.5" />
                    <p className="font-bold text-[#10243A]">Signed Downloads</p>
                    <p className="text-[#4B5E73]">Short-lived URLs scoped to owner ID.</p>
                  </div>
                </div>
              </div>

              <div className="rounded-3xl border border-[#10243A]/12 bg-[#10243A] p-6 sm:p-8 text-white">
                <div className="inline-flex items-center gap-2 rounded-full bg-[#245B9B]/40 px-3 py-1 text-[11px] font-bold uppercase tracking-[0.14em] text-[#A9DCC7]">
                  <FileSpreadsheet className="h-3.5 w-3.5" /> Form Assistant &amp; Eligibility
                </div>
                <h3 className="font-display mt-3 text-2xl text-white">
                  Smart Form Mapping &amp; Deterministic Eligibility
                </h3>
                <p className="mt-2 text-sm text-[#D7E6F5]">
                  Check eligibility across state, income, category, and occupation rules, then map extracted
                  certificate fields into a downloadable application draft.
                </p>
              </div>
            </motion.div>

            {/* Interactive Multilingual Scheme Discovery Preview */}
            <motion.div
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              className="lg:col-span-6 rounded-3xl border border-[#10243A]/12 bg-[#F5F9FC] p-6 sm:p-8"
            >
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-[#245B9B]">
                    Scheme Discovery &amp; Multilingual RAG
                  </p>
                  <h3 className="font-display mt-1 text-2xl text-[#10243A]">
                    Ask in English, हिन्दी, or తెలుగు
                  </h3>
                </div>
                <div className="flex gap-1.5 rounded-full border border-[#10243A]/15 bg-white p-1">
                  {Object.entries(LANG_PREVIEWS).map(([code, item]) => (
                    <button
                      key={code}
                      type="button"
                      onClick={() => setPreviewLang(code)}
                      className={`rounded-full px-3 py-1 text-xs font-semibold transition-colors ${
                        previewLang === code
                          ? 'bg-[#10243A] text-white'
                          : 'text-[#4B5E73] hover:text-[#10243A]'
                      }`}
                    >
                      {item.label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="mt-6 space-y-4">
                <div className="rounded-2xl border border-[#245B9B]/20 bg-white p-4">
                  <p className="text-[10px] font-bold uppercase tracking-wider text-[#245B9B]">
                    Citizen Question ({LANG_PREVIEWS[previewLang].label})
                  </p>
                  <p className="mt-1 text-sm font-semibold text-[#10243A]">
                    {LANG_PREVIEWS[previewLang].sampleQ}
                  </p>
                </div>
                <div className="rounded-2xl border border-[#176B52]/25 bg-[#E6F4EF] p-4">
                  <p className="text-[10px] font-bold uppercase tracking-wider text-[#176B52]">
                    Verified Grounded Answer
                  </p>
                  <p className="mt-1 text-sm leading-relaxed text-[#10243A]">
                    {LANG_PREVIEWS[previewLang].sampleA}
                  </p>
                </div>
              </div>

              <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-[#10243A]/10 pt-5">
                <span className="inline-flex items-center gap-1.5 text-xs font-medium text-[#4B5E73]">
                  <Languages className="h-4 w-4 text-[#245B9B]" />
                  Powered by Hybrid Vector + Keyword Search
                </span>
                <Link
                  to="/schemes"
                  className="inline-flex items-center gap-1.5 text-xs font-bold text-[#245B9B] hover:underline"
                >
                  Explore 10,494+ Schemes <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            </motion.div>
          </div>
        </section>

        {/* 5. Security, Privacy & FAQ Section */}
        <section className="py-16 sm:py-20 bg-[#F5F9FC]">
          <div className="mx-auto max-w-4xl px-4 sm:px-6 lg:px-8">
            <div className="text-center mb-10">
              <div className="inline-flex items-center gap-2 rounded-full border border-[#176B52]/25 bg-[#E6F4EF] px-3.5 py-1 text-[11px] font-bold uppercase tracking-[0.16em] text-[#176B52]">
                <ShieldCheck className="h-3.5 w-3.5" /> Security &amp; Privacy First
              </div>
              <h2 className="font-display mt-3 text-3xl text-[#10243A]">
                Frequently Asked Questions
              </h2>
            </div>

            <div className="space-y-3">
              {FAQS.map((item, idx) => {
                const open = openFaq === idx;
                return (
                  <div
                    key={item.q}
                    className="rounded-2xl border border-[#10243A]/12 bg-white overflow-hidden"
                  >
                    <button
                      type="button"
                      onClick={() => setOpenFaq(open ? -1 : idx)}
                      className="flex w-full items-center justify-between px-5 py-4 text-left text-sm font-semibold text-[#10243A]"
                      aria-expanded={open}
                    >
                      <span>{item.q}</span>
                      <ChevronDown
                        className={`h-4 w-4 text-[#245B9B] transition-transform ${
                          open ? 'rotate-180' : ''
                        }`}
                      />
                    </button>
                    {open && (
                      <div className="border-t border-[#10243A]/10 px-5 py-4 text-xs leading-relaxed text-[#4B5E73]">
                        {item.a}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        {/* 6. Final CTA */}
        <section className="bg-gradient-to-r from-[#10243A] via-[#245B9B] to-[#176B52] py-14 text-white">
          <div className="mx-auto max-w-5xl px-4 text-center sm:px-6 lg:px-8 space-y-5">
            <h2 className="font-display text-3xl sm:text-4xl text-white">
              Ready to Unlock Your Eligible Government Benefits?
            </h2>
            <p className="mx-auto max-w-2xl text-sm text-[#D7E6F5]">
              Create your private citizen vault with 6-digit Email OTP verification and start exploring
              schemes in English, Hindi, or Telugu.
            </p>
            <div className="flex flex-wrap justify-center gap-3 pt-2">
              <Link
                to={isAuthenticated ? '/dashboard' : '/register'}
                className="inline-flex items-center gap-2 rounded-full bg-[#A9DCC7] px-7 py-3 text-sm font-bold text-[#10243A] hover:bg-white transition-colors"
              >
                <span>{isAuthenticated ? 'Go to Dashboard' : 'Create Citizen Account'}</span>
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/how-it-works"
                className="inline-flex items-center gap-2 rounded-full border border-white/30 px-7 py-3 text-sm font-semibold text-white hover:bg-white/10 transition-colors"
              >
                <span>Learn How It Works</span>
              </Link>
            </div>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  );
}
