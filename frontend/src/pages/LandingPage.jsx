import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  ArrowUpRight,
  FileSearch,
  Bot,
  CheckCircle2,
  ClipboardCheck,
  Languages,
  Sparkles,
  ExternalLink,
  ShieldCheck,
  BookOpen,
} from 'lucide-react';
import { motion, useReducedMotion, useScroll, useTransform } from 'framer-motion';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import {
  EditorialHeadline,
  ImageRevealMask,
  InfiniteMarquee,
  RevealSection,
  ScrollProgressBar,
  StaggerGroup,
  StaggerItem,
} from '../components/animations/MotionPrimitives';
import { useLanguage } from '../context/LanguageContext';
import { schemeService } from '../services/domainServices';
import heroCitizenImg from '../assets/hero-citizen.jpg';
import trustEditorialImg from '../assets/trust-editorial.jpg';

const CAPABILITY_MARQUEE = [
  'Jina AI v3 Multilingual Vectors',
  'Gemini Conversational Copilot',
  '10,493+ Verified Welfare Schemes',
  'English • हिन्दी • తెలుగు',
  'Tesseract OCR Document Vault',
  'Smart Application Copilot',
];

const PROCESS_STEPS = [
  {
    num: '01',
    title: 'Discover a service.',
    desc: 'Search 10,493+ Central and State welfare schemes indexed with Jina v3 semantic retrieval.',
  },
  {
    num: '02',
    title: 'Understand eligibility.',
    desc: 'Run a clear, rule-based eligibility assessment without decoding dense government circulars.',
  },
  {
    num: '03',
    title: 'Prepare documents.',
    desc: 'Upload Aadhaar, Income, Caste, or Land records for OCR extraction and a personalized checklist.',
  },
  {
    num: '04',
    title: 'Complete application.',
    desc: 'Use the Smart Application Copilot to pre-fill verified fields and verify official .gov.in links.',
  },
  {
    num: '05',
    title: 'Track preparation.',
    desc: 'Follow your submission milestones and keep every certificate organized in your Citizen Vault.',
  },
];

const AI_CAPABILITIES = [
  {
    icon: FileSearch,
    title: 'Intelligent document understanding',
    desc: 'Extract structured fields from Aadhaar, Income Certificates, and Pattadar Passbooks with OCR review.',
  },
  {
    icon: Bot,
    title: 'AI government assistant',
    desc: 'Ask questions in plain language and receive grounded answers with official portal citations.',
  },
  {
    icon: CheckCircle2,
    title: 'Eligibility assessment',
    desc: 'Transparent criteria matching that explains why a scheme fits—and what may be missing.',
  },
  {
    icon: ClipboardCheck,
    title: 'Document checklist',
    desc: 'Cross-checks required scheme documents against certificates already stored in your vault.',
  },
  {
    icon: Languages,
    title: 'Multilingual assistance',
    desc: 'Switch seamlessly between English, Hindi, and Telugu across navigation and AI guidance.',
  },
  {
    icon: Sparkles,
    title: 'Smart application copilot',
    desc: 'Pre-fills citizen details from your verified profile to reduce manual errors before portal entry.',
  },
];

const MULTILINGUAL_DEMOS = {
  en: {
    label: 'English',
    prompt: 'Am I eligible for PM-KISAN if I own 1.5 acres in Andhra Pradesh?',
    reply:
      'Yes. Landholding farmer families with cultivable land up to 2 hectares qualify for ₹6,000/year in three ₹2,000 installments under PM-KISAN, provided e-KYC and Aadhaar-bank seeding are complete.',
    citation: 'pmkisan.gov.in • Operational Guidelines §3.1',
  },
  hi: {
    label: 'हिन्दी',
    prompt: 'क्या आयुष्मान भारत के लिए मेरी आय प्रमाण पत्र की आवश्यकता है?',
    reply:
      'आयुष्मान भारत (PM-JAY) के अंतर्गत पात्रता SECC 2011 और राज्य राशन कार्ड डेटा पर आधारित होती है। आधार कार्ड और राशन कार्ड के साथ अपनी पात्रता तुरंत जांचें।',
    citation: 'pmjay.gov.in • नागरिक पात्रता मार्गदर्शिका',
  },
  te: {
    label: 'తెలుగు',
    prompt: 'నేను విద్యార్థి స్కాలర్‌షిప్ కోసం ఏ పత్రాలు సిద్ధం చేయాలి?',
    reply:
      'నేషనల్ స్కాలర్‌షిప్ పోర్టల్ (NSP) కోసం ఆధార్ కార్డు, ఆదాయ ధృవీకరణ పత్రం, కుల ధృవీకరణ పత్రం, బోనఫైడ్ మరియు బ్యాంక్ పాస్‌బుక్ అవసరం.',
    citation: 'scholarships.gov.in • NSP డాక్యుమెంట్ చెక్‌లిస్ట్',
  },
};

export default function LandingPage() {
  const { t } = useLanguage();
  const reduced = useReducedMotion();
  const [schemes, setSchemes] = useState([]);
  const [activeLangDemo, setActiveLangDemo] = useState('en');
  const { scrollY } = useScroll();
  const heroImageY = useTransform(scrollY, [0, 500], [0, reduced ? 0 : 40]);

  useEffect(() => {
    schemeService
      .getSchemes()
      .then((res) => setSchemes((res.schemes || []).slice(0, 4)))
      .catch(() => {});
  }, []);

  const demo = MULTILINGUAL_DEMOS[activeLangDemo];

  return (
    <div className="min-h-screen flex flex-col bg-[#070B0E] text-[#F1F5F9]">
      <ScrollProgressBar />
      <Navbar />

      <main className="flex-1">
        {/* 1. CINEMATIC OBSIDIAN & LUMINOUS EMERALD HERO */}
        <section className="relative overflow-hidden bg-[#070B0E] bg-cyber-grid bg-ambient-glow border-b border-white/10">
          <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8 lg:py-24">
            <div className="grid items-center gap-12 lg:grid-cols-12">
              <div className="lg:col-span-7 space-y-8">
                <div className="inline-flex items-center gap-2.5 rounded-full border border-[#10B981]/35 bg-[#121B20] px-4 py-1.5 text-[11px] font-bold uppercase tracking-[0.18em] text-[#10B981]">
                  <span className="h-2 w-2 rounded-full bg-[#10B981] shadow-[0_0_8px_#10B981]" />
                  {t.hero.badge}
                </div>

                <h1 className="font-display text-4xl font-bold leading-[0.96] tracking-tight text-[#F1F5F9] sm:text-6xl lg:text-[4.4rem]">
                  <EditorialHeadline lines={[t.hero.line1, t.hero.line2]} />
                </h1>

                <p className="max-w-xl text-base leading-relaxed text-[#94A3B8] sm:text-lg">
                  {t.hero.subtitle}
                </p>

                <div className="flex flex-wrap items-center gap-3.5 pt-1">
                  <Link
                    to="/schemes"
                    className="group inline-flex items-center gap-2.5 rounded-full bg-[#10B981] px-7 py-4 text-sm font-bold text-[#070B0E] shadow-[0_0_30px_rgba(16,185,129,0.3)] transition-all duration-300 hover:bg-[#34D399] hover:-translate-y-0.5"
                  >
                    <span>{t.hero.ctaPrimary}</span>
                    <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
                  </Link>
                  <Link
                    to="/ai-assistant"
                    className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-[#121B20] px-6 py-4 text-sm font-semibold text-[#F1F5F9] transition-all hover:border-[#10B981]/50 hover:bg-[#18242B]"
                  >
                    <Bot className="h-4 w-4 text-[#10B981]" />
                    <span>{t.hero.ctaSecondary}</span>
                  </Link>
                </div>

                <div className="grid grid-cols-3 gap-4 border-t border-white/10 pt-6 max-w-lg">
                  <div>
                    <p className="font-display text-2xl font-bold text-[#10B981] sm:text-3xl">10,493+</p>
                    <p className="text-[11px] font-medium text-[#94A3B8]">{t.hero.statSchemes}</p>
                  </div>
                  <div>
                    <p className="font-display text-2xl font-bold text-[#F1F5F9] sm:text-3xl">EN · हि · తె</p>
                    <p className="text-[11px] font-medium text-[#94A3B8]">{t.hero.statLangs}</p>
                  </div>
                  <div>
                    <p className="font-display text-2xl font-bold text-[#F59E0B] sm:text-3xl">100%</p>
                    <p className="text-[11px] font-medium text-[#94A3B8]">{t.hero.statGrounded}</p>
                  </div>
                </div>
              </div>

              <div className="lg:col-span-5 relative">
                <motion.div style={{ y: heroImageY }} className="relative">
                  <ImageRevealMask className="overflow-hidden rounded-[2rem] border border-white/15 bg-[#121B20] p-2.5 shadow-[0_25px_70px_rgba(0,0,0,0.6)]">
                    <img
                      src={heroCitizenImg}
                      alt="Indian citizen reviewing welfare scheme documents"
                      className="h-[420px] w-full rounded-[1.4rem] object-cover sm:h-[490px] brightness-95"
                    />
                  </ImageRevealMask>

                  <div className="hidden sm:flex items-center gap-3 absolute -bottom-5 -left-5 rounded-2xl border border-[#10B981]/35 bg-[#0D1418]/95 backdrop-blur-md px-4 py-3 shadow-2xl">
                    <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#10B981]/15 text-[#10B981]">
                      <ShieldCheck className="h-5 w-5" />
                    </span>
                    <div>
                      <p className="text-xs font-bold text-[#F1F5F9]">Jina v3 + pgvector Ready</p>
                      <p className="text-[11px] text-[#94A3B8]">1024-dim semantic retrieval</p>
                    </div>
                  </div>
                </motion.div>
              </div>
            </div>
          </div>
        </section>

        {/* 2. INFINITE CAPABILITY MARQUEE */}
        <section className="border-b border-white/10 bg-[#0D1418] py-4">
          <InfiniteMarquee
            items={CAPABILITY_MARQUEE}
            duration="32s"
            renderItem={(item) => (
              <span className="mx-6 inline-flex items-center gap-3 text-xs font-semibold uppercase tracking-[0.2em] text-[#94A3B8]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#10B981]" />
                {item}
              </span>
            )}
          />
        </section>

        {/* 3. MULTILINGUAL AI COPILOT DEMO */}
        <section className="py-20 lg:py-28 bg-[#070B0E]">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="grid gap-12 lg:grid-cols-12 lg:items-center">
              <RevealSection className="lg:col-span-5 space-y-6">
                <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#10B981]">
                  {t.home.copilotEyebrow}
                </p>
                <h2 className="font-display text-3xl font-bold leading-[1.02] text-[#F1F5F9] sm:text-5xl">
                  {t.home.copilotTitle}
                </h2>
                <p className="text-sm leading-relaxed text-[#94A3B8] sm:text-base">
                  {t.home.copilotDesc}
                </p>

                <div className="flex flex-wrap gap-2 pt-2" role="tablist" aria-label="Language preview">
                  {Object.entries(MULTILINGUAL_DEMOS).map(([code, item]) => (
                    <button
                      key={code}
                      type="button"
                      role="tab"
                      aria-selected={activeLangDemo === code}
                      onClick={() => setActiveLangDemo(code)}
                      className={`rounded-full px-4 py-2 text-xs font-semibold transition-all ${
                        activeLangDemo === code
                          ? 'bg-[#10B981] text-[#070B0E] font-bold'
                          : 'border border-white/15 bg-[#121B20] text-[#94A3B8] hover:text-[#F1F5F9]'
                      }`}
                    >
                      {item.label}
                    </button>
                  ))}
                </div>

                <Link
                  to="/ai-assistant"
                  className="inline-flex items-center gap-2 text-sm font-semibold text-[#10B981] hover:text-[#34D399]"
                >
                  {t.home.tryAssistant} <ArrowUpRight className="h-4 w-4" />
                </Link>
              </RevealSection>

              <RevealSection delay={0.1} className="lg:col-span-7">
                <div className="rounded-[2rem] border border-white/15 bg-[#121B20] p-6 sm:p-8 shadow-2xl">
                  <div className="space-y-4">
                    <div className="flex items-center justify-between border-b border-white/10 pb-3">
                      <span className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#10B981]">
                        Live Assistant Preview • {demo.label}
                      </span>
                      <span className="rounded-full border border-[#F59E0B]/35 bg-[#F59E0B]/10 px-2.5 py-0.5 text-[10px] font-semibold text-[#F59E0B]">
                        Jina v3 + Gemini
                      </span>
                    </div>

                    <div className="rounded-2xl bg-[#0D1418] p-4 border border-white/10">
                      <p className="text-[10px] font-bold uppercase tracking-wider text-[#94A3B8]">
                        Citizen Question
                      </p>
                      <p className="mt-1 text-sm font-medium text-[#F1F5F9]">{demo.prompt}</p>
                    </div>

                    <div className="rounded-2xl border border-[#10B981]/30 bg-[#064E3B]/35 p-5 text-[#F1F5F9]">
                      <p className="text-[10px] font-bold uppercase tracking-wider text-[#10B981]">
                        JANSAARTHI-AI Response
                      </p>
                      <p className="mt-2 text-sm leading-relaxed text-[#F1F5F9]/95">{demo.reply}</p>
                      <div className="mt-4 inline-flex items-center gap-1.5 rounded-full border border-[#10B981]/30 bg-[#070B0E]/60 px-3 py-1 text-[11px] font-medium text-[#10B981]">
                        <BookOpen className="h-3 w-3" />
                        <span>{demo.citation}</span>
                      </div>
                    </div>
                  </div>
                </div>
              </RevealSection>
            </div>
          </div>
        </section>

        {/* 4. SCHEME DISCOVERY SHOWCASE */}
        <section className="py-20 bg-[#0D1418] border-y border-white/10">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="flex flex-wrap items-end justify-between gap-6 mb-12">
              <div className="space-y-2 max-w-xl">
                <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#10B981]">
                  {t.home.schemesEyebrow}
                </p>
                <h2 className="font-display text-3xl font-bold text-[#F1F5F9] sm:text-5xl">
                  {t.home.schemesTitle}
                </h2>
              </div>
              <Link
                to="/schemes"
                className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-[#121B20] px-5 py-2.5 text-xs font-semibold text-[#F1F5F9] hover:border-[#10B981] transition-colors"
              >
                {t.home.exploreAll} <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>

            <StaggerGroup className="grid gap-5 md:grid-cols-2">
              {schemes.map((scheme, idx) => (
                <StaggerItem key={scheme.id}>
                  <Link
                    to={`/schemes/${scheme.id}`}
                    className="group flex h-full flex-col justify-between rounded-3xl border border-white/10 bg-[#121B20] p-7 transition-all duration-300 hover:border-[#10B981]/60 hover:-translate-y-1"
                  >
                    <div>
                      <div className="flex items-center justify-between gap-3">
                        <span className="rounded-full border border-[#10B981]/30 bg-[#10B981]/10 px-3 py-1 text-[11px] font-bold uppercase tracking-wider text-[#10B981]">
                          {scheme.level} · {scheme.category}
                        </span>
                        <span className="font-editorial italic text-xl text-[#F59E0B]">
                          0{idx + 1}
                        </span>
                      </div>
                      <h3 className="font-heading mt-4 text-2xl font-bold text-[#F1F5F9] group-hover:text-[#10B981] transition-colors">
                        {scheme.name}
                      </h3>
                      <p className="mt-2 text-sm leading-relaxed text-[#94A3B8]">
                        {scheme.benefitSummary}
                      </p>
                    </div>

                    <div className="mt-6 flex items-center justify-between border-t border-white/10 pt-4 text-xs font-semibold text-[#94A3B8]">
                      <span>{scheme.ministry}</span>
                      <span className="inline-flex items-center gap-1 text-[#10B981]">
                        {t.home.viewBrief} <ExternalLink className="h-3.5 w-3.5" />
                      </span>
                    </div>
                  </Link>
                </StaggerItem>
              ))}
            </StaggerGroup>
          </div>
        </section>

        {/* 5. STICKY 5-STEP WORKFLOW */}
        <section className="py-20 lg:py-28 bg-[#070B0E]">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="grid gap-12 lg:grid-cols-12">
              <div className="lg:col-span-5 lg:sticky lg:top-28 lg:self-start space-y-5">
                <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#10B981]">
                  {t.home.journeyEyebrow}
                </p>
                <h2 className="font-display text-4xl font-bold leading-[1.02] text-[#F1F5F9] sm:text-5xl">
                  {t.home.journeyTitle}
                </h2>
                <p className="text-sm leading-relaxed text-[#94A3B8]">{t.home.journeyDesc}</p>
                <Link
                  to="/how-it-works"
                  className="inline-flex items-center gap-2 rounded-full bg-[#10B981] px-6 py-3 text-xs font-bold text-[#070B0E] hover:bg-[#34D399] transition-colors"
                >
                  {t.home.seeWorkflow} <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>

              <div className="lg:col-span-7 space-y-4">
                {PROCESS_STEPS.map((step) => (
                  <RevealSection
                    key={step.num}
                    className="flex gap-5 rounded-3xl border border-white/10 bg-[#121B20] p-6 sm:p-7 hover:border-[#10B981]/35 transition-colors"
                  >
                    <span className="font-display text-3xl font-bold text-[#10B981]/70 shrink-0">
                      {step.num}
                    </span>
                    <div>
                      <h3 className="font-heading text-2xl font-bold text-[#F1F5F9]">
                        {step.title}
                      </h3>
                      <p className="mt-1.5 text-sm leading-relaxed text-[#94A3B8]">{step.desc}</p>
                    </div>
                  </RevealSection>
                ))}
              </div>
            </div>
          </div>
        </section>

        {/* 6. CAPABILITIES BENTO */}
        <section className="py-20 bg-[#0D1418] border-y border-white/10">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <RevealSection className="max-w-2xl space-y-3 mb-12">
              <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#10B981]">
                {t.home.archEyebrow}
              </p>
              <h2 className="font-display text-3xl font-bold text-[#F1F5F9] sm:text-5xl">
                {t.home.archTitle}
              </h2>
            </RevealSection>

            <StaggerGroup className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {AI_CAPABILITIES.map((cap) => {
                const Icon = cap.icon;
                return (
                  <StaggerItem key={cap.title}>
                    <div className="h-full rounded-3xl border border-white/10 bg-[#121B20] p-6 transition-all hover:border-[#10B981]/45">
                      <span className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-[#10B981]/15 text-[#10B981]">
                        <Icon className="h-5 w-5" />
                      </span>
                      <h3 className="font-heading mt-4 text-xl font-bold text-[#F1F5F9]">
                        {cap.title}
                      </h3>
                      <p className="mt-2 text-sm leading-relaxed text-[#94A3B8]">{cap.desc}</p>
                    </div>
                  </StaggerItem>
                );
              })}
            </StaggerGroup>
          </div>
        </section>

        {/* 7. CITIZEN IMPACT CTA */}
        <section className="py-20 lg:py-28 bg-[#070B0E]">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="grid gap-12 lg:grid-cols-12 lg:items-center">
              <div className="lg:col-span-5">
                <ImageRevealMask className="overflow-hidden rounded-[2rem] border border-white/15 bg-[#121B20] p-2.5">
                  <img
                    src={trustEditorialImg}
                    alt="Organized citizen documents and digital verification"
                    className="h-[360px] w-full rounded-[1.4rem] object-cover"
                  />
                </ImageRevealMask>
              </div>

              <div className="lg:col-span-7 space-y-6">
                <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#10B981]">
                  {t.home.impactEyebrow}
                </p>
                <h2 className="font-display text-3xl font-bold text-[#F1F5F9] sm:text-4xl">
                  {t.home.impactTitle}
                </h2>
                <p className="font-editorial italic text-2xl text-[#F59E0B] leading-relaxed">
                  “Understand schemes, prepare documents, and apply with confidence—in English,
                  हिन्दी, or తెలుగు.”
                </p>

                <div className="flex flex-wrap gap-3 pt-2">
                  <Link
                    to="/register"
                    className="inline-flex items-center gap-2 rounded-full bg-[#10B981] px-7 py-3.5 text-sm font-bold text-[#070B0E] hover:bg-[#34D399] transition-colors"
                  >
                    {t.home.createVault} <ArrowRight className="h-4 w-4" />
                  </Link>
                  <Link
                    to="/eligibility"
                    className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-[#121B20] px-6 py-3.5 text-sm font-semibold text-[#F1F5F9] hover:border-[#10B981]/50 transition-colors"
                  >
                    {t.home.runEligibility}
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  );
}
