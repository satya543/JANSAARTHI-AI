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
  'Intelligent Document Understanding',
  'AI Government Assistant',
  'Eligibility Assessment',
  'Personalized Checklists',
  'English • हिन्दी • తెలుగు',
  'Smart Application Copilot',
  '10,000+ Welfare Schemes Register',
];

const PROCESS_STEPS = [
  {
    num: '01',
    title: 'Discover a service.',
    desc: 'Search verified Central and State welfare schemes filtered by life stage, occupation, or state.',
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

const CITIZEN_STORIES = [
  {
    quote:
      'I uploaded my income certificate in Telugu and immediately saw which scholarships my daughter qualified for—without visiting three different offices.',
    name: 'Lakshmi Narayana',
    location: 'Guntur, Andhra Pradesh',
  },
  {
    quote:
      'The checklist showed me my bank seeding was missing before I even opened the PM-KISAN portal. Saved me weeks of rejected forms.',
    name: 'Rameshwar Patel',
    location: 'Sehore, Madhya Pradesh',
  },
  {
    quote:
      'Comparing state housing schemes side by side in plain language felt like having a patient civic advisor at home.',
    name: 'Ananya Deshmukh',
    location: 'Nagpur, Maharashtra',
  },
];

export default function LandingPage() {
  const { t } = useLanguage();
  const reduced = useReducedMotion();
  const [schemes, setSchemes] = useState([]);
  const [activeLangDemo, setActiveLangDemo] = useState('en');
  const { scrollY } = useScroll();
  const heroImageY = useTransform(scrollY, [0, 500], [0, reduced ? 0 : 44]);

  useEffect(() => {
    schemeService
      .getSchemes()
      .then((res) => setSchemes((res.schemes || []).slice(0, 4)))
      .catch(() => {});
  }, []);

  const demo = MULTILINGUAL_DEMOS[activeLangDemo];

  return (
    <div className="min-h-screen flex flex-col bg-[#F5F2E8] text-[#30352F]">
      <ScrollProgressBar />
      <Navbar />

      <main className="flex-1">
        {/* 1. CINEMATIC EDITORIAL HERO */}
        <section className="relative overflow-hidden bg-[#DCE3C8] bg-editorial-grid border-b border-[#B7C5A5]">
          <div className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8 lg:py-24">
            <div className="grid items-center gap-12 lg:grid-cols-12">
              <div className="lg:col-span-7 space-y-8">
                <div className="inline-flex items-center gap-2.5 rounded-full border border-[#405B43]/30 bg-[#F5F2E8]/90 px-4 py-1.5 text-[11px] font-bold uppercase tracking-[0.18em] text-[#405B43]">
                  <span className="h-2 w-2 rounded-full bg-[#405B43]" />
                  {t.hero.badge}
                </div>

                <h1 className="font-display text-4xl uppercase leading-[0.94] tracking-tight text-[#293F30] sm:text-6xl lg:text-[4.5rem]">
                  <EditorialHeadline lines={[t.hero.line1, t.hero.line2]} />
                </h1>

                <p className="max-w-xl text-base leading-relaxed text-[#30352F]/90 sm:text-lg">
                  {t.hero.subtitle}
                </p>

                <div className="flex flex-wrap items-center gap-3.5 pt-1">
                  <Link
                    to="/schemes"
                    className="group inline-flex items-center gap-2.5 rounded-full bg-[#293F30] px-7 py-4 text-sm font-semibold text-[#F5F2E8] shadow-sm transition-all duration-300 hover:bg-[#405B43] hover:-translate-y-0.5"
                  >
                    <span>{t.hero.ctaPrimary}</span>
                    <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
                  </Link>
                  <Link
                    to="/ai-assistant"
                    className="inline-flex items-center gap-2 rounded-full border border-[#405B43] bg-[#F5F2E8]/85 px-6 py-4 text-sm font-semibold text-[#293F30] transition-all hover:bg-[#F5F2E8]"
                  >
                    <Bot className="h-4 w-4 text-[#405B43]" />
                    <span>{t.hero.ctaSecondary}</span>
                  </Link>
                </div>

                <div className="grid grid-cols-3 gap-4 border-t border-[#405B43]/20 pt-6 max-w-lg">
                  <div>
                    <p className="font-display text-2xl text-[#293F30] sm:text-3xl">10,000+</p>
                    <p className="text-[11px] font-medium text-[#30352F]/75">Indexed Schemes</p>
                  </div>
                  <div>
                    <p className="font-display text-2xl text-[#293F30] sm:text-3xl">EN · हि · తె</p>
                    <p className="text-[11px] font-medium text-[#30352F]/75">Native Guidance</p>
                  </div>
                  <div>
                    <p className="font-display text-2xl text-[#293F30] sm:text-3xl">100%</p>
                    <p className="text-[11px] font-medium text-[#30352F]/75">.gov.in Grounded</p>
                  </div>
                </div>
              </div>

              <div className="lg:col-span-5 relative">
                <motion.div style={{ y: heroImageY }} className="relative">
                  <ImageRevealMask className="overflow-hidden rounded-[2rem] border border-[#B7C5A5] bg-[#F5F2E8] p-3 shadow-2xl">
                    <img
                      src={heroCitizenImg}
                      alt="Indian citizen calmly reviewing welfare scheme documents at home"
                      className="h-[420px] w-full rounded-[1.4rem] object-cover sm:h-[490px]"
                    />
                  </ImageRevealMask>

                  {/* Floating Editorial Verification Card */}
                  <div className="hidden sm:flex items-center gap-3 absolute -bottom-5 -left-5 rounded-2xl border border-[#B7C5A5] bg-[#F5F2E8] px-4 py-3 shadow-lg">
                    <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#DCE3C8] text-[#293F30]">
                      <ShieldCheck className="h-5 w-5" />
                    </span>
                    <div>
                      <p className="text-xs font-bold text-[#293F30]">Document Vault Ready</p>
                      <p className="text-[11px] text-[#30352F]/75">OCR verified • PII encrypted</p>
                    </div>
                  </div>
                </motion.div>
              </div>
            </div>
          </div>
        </section>

        {/* 2. INFINITE CAPABILITY MARQUEE */}
        <section className="border-b border-[#B7C5A5] bg-[#293F30] py-4 text-[#F5F2E8]">
          <InfiniteMarquee
            items={CAPABILITY_MARQUEE}
            duration="32s"
            renderItem={(item) => (
              <span className="mx-6 inline-flex items-center gap-3 text-xs font-semibold uppercase tracking-[0.2em] text-[#DCE3C8]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#B7C5A5]" />
                {item}
              </span>
            )}
          />
        </section>

        {/* 3. MULTILINGUAL & AI ASSISTANT LIVE DEMONSTRATION */}
        <section className="py-20 lg:py-28 bg-[#F5F2E8]">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="grid gap-12 lg:grid-cols-12 lg:items-center">
              <RevealSection className="lg:col-span-5 space-y-6">
                <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#405B43]">
                  Multilingual Civic Copilot
                </p>
                <h2 className="font-display text-3xl uppercase leading-[0.98] text-[#293F30] sm:text-5xl">
                  Ask in Your Language. Verify Every Source.
                </h2>
                <p className="text-sm leading-relaxed text-[#30352F]/85 sm:text-base">
                  Whether you read English, Hindi, or Telugu, JANSAARTHI-AI translates dense
                  government circulars into clear answers backed by official portal citations.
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
                          ? 'bg-[#293F30] text-[#F5F2E8]'
                          : 'border border-[#B7C5A5] bg-[#E8EDDC] text-[#293F30] hover:bg-[#DCE3C8]'
                      }`}
                    >
                      {item.label}
                    </button>
                  ))}
                </div>

                <Link
                  to="/ai-assistant"
                  className="inline-flex items-center gap-2 text-sm font-semibold text-[#293F30] underline underline-offset-4 hover:text-[#405B43]"
                >
                  Try the interactive AI Assistant <ArrowUpRight className="h-4 w-4" />
                </Link>
              </RevealSection>

              <RevealSection delay={0.1} className="lg:col-span-7">
                <div className="rounded-[2rem] border border-[#B7C5A5] bg-[#E8EDDC]/70 p-6 sm:p-8 shadow-sm">
                  <div className="space-y-4">
                    <div className="flex items-center justify-between border-b border-[#B7C5A5]/70 pb-3">
                      <span className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#405B43]">
                        Live Assistant Preview • {demo.label}
                      </span>
                      <span className="rounded-full bg-[#DCE3C8] px-2.5 py-0.5 text-[10px] font-semibold text-[#293F30]">
                        Grounded RAG
                      </span>
                    </div>

                    <div className="rounded-2xl bg-[#F5F2E8] p-4 border border-[#D8D0BD]">
                      <p className="text-[10px] font-bold uppercase tracking-wider text-[#405B43]">
                        Citizen Question
                      </p>
                      <p className="mt-1 text-sm font-medium text-[#293F30]">{demo.prompt}</p>
                    </div>

                    <div className="rounded-2xl bg-[#293F30] p-5 text-[#F5F2E8]">
                      <p className="text-[10px] font-bold uppercase tracking-wider text-[#B7C5A5]">
                        JANSAARTHI-AI Response
                      </p>
                      <p className="mt-2 text-sm leading-relaxed text-[#F5F2E8]/95">{demo.reply}</p>
                      <div className="mt-4 inline-flex items-center gap-1.5 rounded-full bg-[#405B43] px-3 py-1 text-[11px] font-medium text-[#DCE3C8]">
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
        <section className="py-20 bg-[#E8EDDC]/75 border-y border-[#B7C5A5]">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="flex flex-wrap items-end justify-between gap-6 mb-12">
              <div className="space-y-2 max-w-xl">
                <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#405B43]">
                  Verified Welfare Directory
                </p>
                <h2 className="font-display text-3xl uppercase text-[#293F30] sm:text-5xl">
                  Central &amp; State Schemes
                </h2>
              </div>
              <Link
                to="/schemes"
                className="inline-flex items-center gap-2 rounded-full border border-[#405B43] bg-[#F5F2E8] px-5 py-2.5 text-xs font-semibold text-[#293F30] hover:bg-[#DCE3C8] transition-colors"
              >
                Explore all schemes <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>

            <StaggerGroup className="grid gap-5 md:grid-cols-2">
              {schemes.map((scheme, idx) => (
                <StaggerItem key={scheme.id}>
                  <Link
                    to={`/schemes/${scheme.id}`}
                    className="group flex h-full flex-col justify-between rounded-3xl border border-[#B7C5A5] bg-[#F5F2E8] p-7 transition-all duration-300 hover:border-[#293F30] hover:-translate-y-1 hover:shadow-md"
                  >
                    <div>
                      <div className="flex items-center justify-between gap-3">
                        <span className="rounded-full bg-[#DCE3C8] px-3 py-1 text-[11px] font-bold uppercase tracking-wider text-[#293F30]">
                          {scheme.level} · {scheme.category}
                        </span>
                        <span className="font-editorial italic text-lg text-[#405B43]">
                          0{idx + 1}
                        </span>
                      </div>
                      <h3 className="font-heading mt-4 text-2xl font-bold uppercase text-[#293F30] group-hover:text-[#405B43] transition-colors">
                        {scheme.name}
                      </h3>
                      <p className="mt-2 text-sm leading-relaxed text-[#30352F]/85">
                        {scheme.benefitSummary}
                      </p>
                    </div>

                    <div className="mt-6 flex items-center justify-between border-t border-[#D8D0BD] pt-4 text-xs font-semibold text-[#405B43]">
                      <span>{scheme.ministry}</span>
                      <span className="inline-flex items-center gap-1 text-[#293F30]">
                        View Brief <ExternalLink className="h-3.5 w-3.5" />
                      </span>
                    </div>
                  </Link>
                </StaggerItem>
              ))}
            </StaggerGroup>
          </div>
        </section>

        {/* 5. STICKY HOW-IT-WORKS STORYTELLING */}
        <section className="py-20 lg:py-28 bg-[#F5F2E8]">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="grid gap-12 lg:grid-cols-12">
              <div className="lg:col-span-5 lg:sticky lg:top-28 lg:self-start space-y-5">
                <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#405B43]">
                  5-Step Citizen Journey
                </p>
                <h2 className="font-display text-4xl uppercase leading-[0.95] text-[#293F30] sm:text-5xl">
                  From Confusion to Ready Application.
                </h2>
                <p className="text-sm leading-relaxed text-[#30352F]/85">
                  Every step is designed to reduce rejected forms, eliminate missing documents, and
                  keep you in control before you submit on an official portal.
                </p>
                <Link
                  to="/how-it-works"
                  className="inline-flex items-center gap-2 rounded-full bg-[#405B43] px-6 py-3 text-xs font-semibold text-[#F5F2E8] hover:bg-[#293F30] transition-colors"
                >
                  See detailed workflow <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>

              <div className="lg:col-span-7 space-y-4">
                {PROCESS_STEPS.map((step) => (
                  <RevealSection
                    key={step.num}
                    className="flex gap-5 rounded-3xl border border-[#B7C5A5] bg-[#E8EDDC]/65 p-6 sm:p-7"
                  >
                    <span className="font-display text-3xl text-[#405B43]/60 shrink-0">
                      {step.num}
                    </span>
                    <div>
                      <h3 className="font-heading text-2xl font-bold uppercase text-[#293F30]">
                        {step.title}
                      </h3>
                      <p className="mt-1.5 text-sm leading-relaxed text-[#30352F]/85">{step.desc}</p>
                    </div>
                  </RevealSection>
                ))}
              </div>
            </div>
          </div>
        </section>

        {/* 6. CAPABILITIES BENTO */}
        <section className="py-20 bg-[#DCE3C8]/75 border-y border-[#B7C5A5]">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <RevealSection className="max-w-2xl space-y-3 mb-12">
              <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#405B43]">
                Platform Architecture
              </p>
              <h2 className="font-display text-3xl uppercase text-[#293F30] sm:text-5xl">
                Built for Clarity &amp; Trust
              </h2>
            </RevealSection>

            <StaggerGroup className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {AI_CAPABILITIES.map((cap) => {
                const Icon = cap.icon;
                return (
                  <StaggerItem key={cap.title}>
                    <div className="h-full rounded-3xl border border-[#B7C5A5] bg-[#F5F2E8] p-6 transition-all hover:border-[#293F30]">
                      <span className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-[#DCE3C8] text-[#293F30]">
                        <Icon className="h-5 w-5" />
                      </span>
                      <h3 className="font-heading mt-4 text-xl font-bold uppercase text-[#293F30]">
                        {cap.title}
                      </h3>
                      <p className="mt-2 text-sm leading-relaxed text-[#30352F]/85">{cap.desc}</p>
                    </div>
                  </StaggerItem>
                );
              })}
            </StaggerGroup>
          </div>
        </section>

        {/* 7. CITIZEN IMPACT & TRUST EDITORIAL */}
        <section className="py-20 lg:py-28 bg-[#F5F2E8]">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="grid gap-12 lg:grid-cols-12 lg:items-center">
              <div className="lg:col-span-5">
                <ImageRevealMask className="overflow-hidden rounded-[2rem] border border-[#B7C5A5] bg-[#E8EDDC] p-2.5 shadow-md">
                  <img
                    src={trustEditorialImg}
                    alt="Organized citizen documents and digital verification"
                    className="h-[380px] w-full rounded-[1.4rem] object-cover"
                  />
                </ImageRevealMask>
              </div>

              <div className="lg:col-span-7 space-y-6">
                <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#405B43]">
                  Citizen Voices &amp; Impact
                </p>
                <h2 className="font-display text-3xl uppercase text-[#293F30] sm:text-4xl">
                  Designed for Real Families Across India
                </h2>

                <div className="grid gap-4 sm:grid-cols-3">
                  {CITIZEN_STORIES.map((story) => (
                    <div
                      key={story.name}
                      className="flex flex-col justify-between rounded-2xl border border-[#B7C5A5] bg-[#E8EDDC]/60 p-5"
                    >
                      <p className="font-editorial italic text-base leading-relaxed text-[#293F30]">
                        “{story.quote}”
                      </p>
                      <div className="mt-4 border-t border-[#B7C5A5]/60 pt-3">
                        <p className="text-xs font-bold text-[#293F30]">{story.name}</p>
                        <p className="text-[11px] text-[#405B43]">{story.location}</p>
                      </div>
                    </div>
                  ))}
                </div>

                <div className="flex flex-wrap gap-3 pt-2">
                  <Link
                    to="/register"
                    className="inline-flex items-center gap-2 rounded-full bg-[#293F30] px-7 py-3.5 text-sm font-semibold text-[#F5F2E8] hover:bg-[#405B43] transition-colors"
                  >
                    Create Your Citizen Vault <ArrowRight className="h-4 w-4" />
                  </Link>
                  <Link
                    to="/eligibility"
                    className="inline-flex items-center gap-2 rounded-full border border-[#405B43] px-6 py-3.5 text-sm font-semibold text-[#293F30] hover:bg-[#E8EDDC] transition-colors"
                  >
                    Run Free Eligibility Check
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
