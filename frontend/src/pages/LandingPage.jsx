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
} from 'lucide-react';
import { motion, useReducedMotion, useScroll, useTransform } from 'framer-motion';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import {
  EditorialHeadline,
  InfiniteMarquee,
  RevealSection,
  StaggerGroup,
  StaggerItem,
} from '../components/animations/MotionPrimitives';
import { useLanguage } from '../context/LanguageContext';
import { schemeService } from '../services/domainServices';
import heroCitizenImg from '../assets/hero-citizen.jpg';
import trustEditorialImg from '../assets/trust-editorial.jpg';

const SERVICE_CATEGORIES = [
  'Agriculture & Farmers',
  'Healthcare & PM-JAY',
  'Housing & PMAY',
  'Education & Scholarships',
  'MSME & Mudra Credit',
  'State Welfare Portals',
  'Document OCR Verification',
];

const CAPABILITY_MARQUEE = [
  'Intelligent Document Understanding',
  'AI Government Assistant',
  'Eligibility Assessment',
  'Personalized Checklists',
  'English • हिन्दी • తెలుగు',
  'Smart Application Copilot',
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

export default function LandingPage() {
  const { t } = useLanguage();
  const reduced = useReducedMotion();
  const [schemes, setSchemes] = useState([]);
  const { scrollY } = useScroll();
  const heroImageY = useTransform(scrollY, [0, 500], [0, reduced ? 0 : 48]);

  useEffect(() => {
    schemeService
      .getSchemes()
      .then((res) => setSchemes((res.schemes || []).slice(0, 4)))
      .catch(() => {});
  }, []);

  return (
    <div className="min-h-screen flex flex-col bg-[#F5F2E8] text-[#30352F]">
      <Navbar />

      <main className="flex-1">
        {/* SECTION A — CINEMATIC HERO (Pale Sage) */}
        <section className="relative overflow-hidden bg-[#DCE3C8] border-b border-[#B7C5A5]">
          <div className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8 lg:py-24">
            <div className="grid gap-12 lg:grid-cols-12 lg:items-center">
              <div className="lg:col-span-7 space-y-7">
                <motion.p
                  initial={reduced ? false : { opacity: 0, y: 12 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.6 }}
                  className="inline-flex items-center gap-2 rounded-full border border-[#B7C5A5] bg-[#F5F2E8]/85 px-4 py-1.5 text-[11px] font-semibold uppercase tracking-[0.16em] text-[#293F30]"
                >
                  {t.hero.badge}
                </motion.p>

                <h1 className="font-heading text-5xl font-extrabold uppercase leading-[0.95] tracking-tight text-[#293F30] sm:text-7xl lg:text-[5.25rem]">
                  <EditorialHeadline lines={[t.hero.line1, t.hero.line2]} />
                </h1>

                <motion.p
                  initial={reduced ? false : { opacity: 0, y: 16 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.75, delay: 0.25 }}
                  className="max-w-xl text-base leading-relaxed text-[#30352F] sm:text-lg"
                >
                  {t.hero.subtitle}
                </motion.p>

                <motion.div
                  initial={reduced ? false : { opacity: 0, y: 16 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.75, delay: 0.35 }}
                  className="flex flex-wrap items-center gap-3.5 pt-1"
                >
                  <Link
                    to="/schemes"
                    className="group inline-flex items-center gap-2.5 rounded-full bg-[#405B43] px-7 py-3.5 text-sm font-semibold text-[#F5F2E8] transition-all duration-300 hover:bg-[#293F30] hover:shadow-lg"
                  >
                    <span>{t.hero.ctaPrimary}</span>
                    <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
                  </Link>
                  <Link
                    to="/assistant"
                    className="inline-flex items-center gap-2 rounded-full border border-[#405B43] bg-[#F5F2E8]/80 px-6 py-3.5 text-sm font-semibold text-[#293F30] transition-colors hover:bg-[#F5F2E8]"
                  >
                    <span>{t.hero.ctaSecondary}</span>
                    <ArrowUpRight className="h-4 w-4 text-[#405B43]" />
                  </Link>
                </motion.div>

                <div className="flex flex-wrap items-center gap-6 pt-3 text-xs font-medium text-[#293F30]/80">
                  <span>Official .gov.in Citations</span>
                  <span aria-hidden="true">•</span>
                  <span>English, हिन्दी &amp; తెలుగు</span>
                  <span aria-hidden="true">•</span>
                  <span>OCR Document Vault</span>
                </div>
              </div>

              {/* Layered Editorial Photo Composition */}
              <div className="lg:col-span-5 relative">
                <motion.div
                  style={{ y: heroImageY }}
                  initial={reduced ? false : { opacity: 0, scale: 0.96 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ duration: 0.9, ease: [0.22, 1, 0.36, 1] }}
                  className="relative overflow-hidden rounded-[2rem] border border-[#B7C5A5] bg-[#F5F2E8] p-2.5 shadow-xl"
                >
                  <div className="overflow-hidden rounded-[1.5rem]">
                    <img
                      src={heroCitizenImg}
                      alt="Indian citizens reviewing government scheme documents together"
                      className="h-[380px] w-full object-cover sm:h-[440px] transition-transform duration-700 hover:scale-[1.03]"
                    />
                  </div>
                </motion.div>

                {/* Floating Editorial Info Pill */}
                <div className="animate-float-slow hidden sm:block absolute -bottom-5 -left-6 max-w-[230px] rounded-2xl border border-[#B7C5A5] bg-[#F5F2E8] p-4 shadow-lg">
                  <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-[#405B43]">
                    Verified Guidance
                  </p>
                  <p className="font-heading mt-1 text-lg font-bold text-[#293F30]">
                    Document &amp; Scheme Readiness
                  </p>
                  <p className="mt-1 text-[11px] leading-relaxed text-[#30352F]/80">
                    Check eligibility and prepare checklists before visiting official portals.
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* Infinite Marquee 1: Service Categories */}
          <div className="border-t border-[#B7C5A5] bg-[#E8EDDC] py-3.5">
            <InfiniteMarquee
              items={SERVICE_CATEGORIES}
              duration="34s"
              renderItem={(item) => (
                <span className="mx-6 inline-flex items-center gap-3 text-xs font-semibold uppercase tracking-[0.18em] text-[#293F30]">
                  <span className="h-1.5 w-1.5 rounded-full bg-[#405B43]" />
                  {item}
                </span>
              )}
            />
          </div>
        </section>

        {/* SECTION B — TRUST AND PURPOSE (Warm Ivory) */}
        <section className="bg-[#F5F2E8] py-20 lg:py-28 border-b border-[#D8D0BD]">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="grid gap-12 lg:grid-cols-12 lg:items-center">
              <RevealSection className="lg:col-span-5">
                <div className="overflow-hidden rounded-[2rem] border border-[#D8D0BD] bg-[#E8EDDC] p-2.5">
                  <img
                    src={trustEditorialImg}
                    alt="Organized citizen documents and digital guidance on warm ivory linen"
                    loading="lazy"
                    className="h-[340px] w-full rounded-[1.5rem] object-cover sm:h-[400px]"
                  />
                </div>
              </RevealSection>

              <RevealSection delay={0.12} className="lg:col-span-7 space-y-6">
                <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#405B43]">
                  Trust &amp; Purpose
                </p>
                <h2 className="font-heading text-4xl font-extrabold uppercase leading-[0.98] text-[#293F30] sm:text-6xl">
                  Less Confusion.
                  <br />
                  More Confidence.
                </h2>
                <p className="font-editorial italic text-xl text-[#405B43] sm:text-2xl">
                  Public welfare should never feel locked behind complicated paperwork.
                </p>
                <p className="max-w-2xl text-base leading-relaxed text-[#30352F]">
                  JANSAARTHI-AI translates fragmented eligibility circulars, document requirements,
                  and portal steps into calm, verifiable guidance. Citizens keep full control of
                  their documents and always receive direct links to official{' '}
                  <span className="font-mono text-sm font-semibold text-[#293F30]">.gov.in</span>{' '}
                  portals.
                </p>
                <div className="grid gap-4 pt-2 sm:grid-cols-2">
                  <div className="rounded-2xl border border-[#B7C5A5] bg-[#E8EDDC]/70 p-4">
                    <p className="font-heading text-xl font-bold text-[#293F30]">
                      Citation-Backed Answers
                    </p>
                    <p className="mt-1 text-xs leading-relaxed text-[#30352F]/80">
                      Every AI response links to official scheme guidelines or your own uploaded
                      documents.
                    </p>
                  </div>
                  <div className="rounded-2xl border border-[#B7C5A5] bg-[#E8EDDC]/70 p-4">
                    <p className="font-heading text-xl font-bold text-[#293F30]">
                      Zero Guesswork
                    </p>
                    <p className="mt-1 text-xs leading-relaxed text-[#30352F]/80">
                      Personalized checklists verify what you already have before you start
                      applying.
                    </p>
                  </div>
                </div>
              </RevealSection>
            </div>
          </div>
        </section>

        {/* SECTION C — HOW IT WORKS (Light Sage) */}
        <section className="bg-[#E8EDDC] py-20 lg:py-28 border-b border-[#B7C5A5]">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <RevealSection className="flex flex-wrap items-end justify-between gap-6 mb-12">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#405B43]">
                  Guided Workflow
                </p>
                <h2 className="font-heading mt-2 text-4xl font-extrabold uppercase text-[#293F30] sm:text-5xl">
                  Five Calm Steps from Discovery to Readiness
                </h2>
              </div>
              <Link
                to="/how-it-works"
                className="inline-flex items-center gap-1.5 rounded-full border border-[#405B43] px-5 py-2 text-xs font-semibold text-[#293F30] hover:bg-[#405B43] hover:text-[#F5F2E8] transition-colors"
              >
                Explore Full Process <ArrowUpRight className="h-3.5 w-3.5" />
              </Link>
            </RevealSection>

            <StaggerGroup className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
              {PROCESS_STEPS.map((step) => (
                <StaggerItem key={step.num}>
                  <div className="flex h-full flex-col justify-between rounded-2xl border border-[#B7C5A5] bg-[#F5F2E8] p-6 transition-all duration-300 hover:-translate-y-1 hover:border-[#405B43]">
                    <div>
                      <span className="font-heading text-3xl font-extrabold text-[#405B43]/60">
                        {step.num}
                      </span>
                      <h3 className="font-heading mt-3 text-xl font-bold text-[#293F30]">
                        {step.title}
                      </h3>
                      <p className="mt-2 text-xs leading-relaxed text-[#30352F]/85">{step.desc}</p>
                    </div>
                    <div className="mt-6 h-[2px] w-10 bg-[#B7C5A5]" />
                  </div>
                </StaggerItem>
              ))}
            </StaggerGroup>
          </div>
        </section>

        {/* SECTION D — AI CAPABILITIES (Warm Ivory + Reverse Marquee) */}
        <section className="bg-[#F5F2E8] py-20 lg:py-28 border-b border-[#D8D0BD]">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <RevealSection className="max-w-2xl mb-12">
              <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#405B43]">
                AI Capabilities
              </p>
              <h2 className="font-heading mt-2 text-4xl font-extrabold uppercase text-[#293F30] sm:text-5xl">
                Built to Clarify, Never Overwhelm
              </h2>
            </RevealSection>

            <StaggerGroup className="grid gap-px overflow-hidden rounded-3xl border border-[#B7C5A5] bg-[#B7C5A5] sm:grid-cols-2 lg:grid-cols-3">
              {AI_CAPABILITIES.map((cap) => {
                const Icon = cap.icon;
                return (
                  <StaggerItem key={cap.title} className="bg-[#F5F2E8] p-7 transition-colors hover:bg-[#E8EDDC]/65">
                    <div className="flex h-10 w-10 items-center justify-center rounded-full bg-[#DCE3C8] text-[#293F30]">
                      <Icon className="h-4 w-4" />
                    </div>
                    <h3 className="font-heading mt-4 text-xl font-bold text-[#293F30]">
                      {cap.title}
                    </h3>
                    <p className="mt-2 text-xs leading-relaxed text-[#30352F]/85">{cap.desc}</p>
                  </StaggerItem>
                );
              })}
            </StaggerGroup>
          </div>

          <div className="mt-14 border-y border-[#D8D0BD] bg-[#DCE3C8]/60 py-3.5">
            <InfiniteMarquee
              reverse
              duration="42s"
              items={CAPABILITY_MARQUEE}
              renderItem={(item) => (
                <span className="mx-6 font-editorial italic text-lg text-[#293F30]">
                  {item} <span className="mx-3 text-[#405B43]">✦</span>
                </span>
              )}
            />
          </div>
        </section>

        {/* SECTION E — SCHEME DISCOVERY (Pale Sage) */}
        <section className="bg-[#DCE3C8]/70 py-20 lg:py-28 border-b border-[#B7C5A5]">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <RevealSection className="flex flex-wrap items-end justify-between gap-6 mb-10">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#405B43]">
                  Scheme Discovery
                </p>
                <h2 className="font-heading mt-2 text-4xl font-extrabold uppercase text-[#293F30] sm:text-5xl">
                  Explore Key Citizen Schemes
                </h2>
              </div>
              <Link
                to="/schemes"
                className="inline-flex items-center gap-2 rounded-full bg-[#405B43] px-6 py-2.5 text-xs font-semibold text-[#F5F2E8] hover:bg-[#293F30] transition-colors"
              >
                View All Schemes <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </RevealSection>

            <div className="grid gap-5 md:grid-cols-2">
              {schemes.map((scheme) => (
                <RevealSection key={scheme.id}>
                  <div className="flex h-full flex-col justify-between rounded-2xl border border-[#B7C5A5] bg-[#F5F2E8] p-6 transition-all duration-300 hover:border-[#405B43]">
                    <div>
                      <div className="flex items-center justify-between gap-2">
                        <span className="rounded-full bg-[#DCE3C8] px-3 py-0.5 text-[11px] font-bold text-[#293F30]">
                          {scheme.category}
                        </span>
                        <span className="text-[11px] font-semibold text-[#405B43]">
                          {scheme.level}
                        </span>
                      </div>
                      <h3 className="font-heading mt-3 text-2xl font-bold text-[#293F30]">
                        {scheme.name}
                      </h3>
                      <p className="mt-2 text-xs leading-relaxed text-[#30352F]/85">
                        {scheme.benefitSummary}
                      </p>
                      <p className="mt-3 text-[11px] text-[#405B43]">
                        <span className="font-semibold">Eligibility:</span> {scheme.eligibilitySummary}
                      </p>
                    </div>
                    <div className="mt-5 flex items-center justify-between border-t border-[#D8D0BD] pt-3.5">
                      <a
                        href={scheme.officialUrl}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-xs font-semibold text-[#405B43] hover:underline"
                      >
                        Official Portal <ExternalLink className="h-3 w-3" />
                      </a>
                      <Link
                        to={`/schemes/${scheme.id}`}
                        className="inline-flex items-center gap-1 text-xs font-bold text-[#293F30] hover:underline"
                      >
                        Read Details <ArrowRight className="h-3.5 w-3.5" />
                      </Link>
                    </div>
                  </div>
                </RevealSection>
              ))}
            </div>
          </div>
        </section>

        {/* SECTION F — MULTILINGUAL ACCESSIBILITY (Warm Ivory) */}
        <section className="bg-[#F5F2E8] py-20 lg:py-28 border-b border-[#D8D0BD]">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <RevealSection className="text-center max-w-3xl mx-auto space-y-4">
              <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#405B43]">
                Multilingual Accessibility
              </p>
              <h2 className="font-heading text-4xl font-extrabold uppercase text-[#293F30] sm:text-6xl">
                Your Language. Your Government. Your Rights.
              </h2>
              <p className="text-sm leading-relaxed text-[#30352F]/85">
                Navigate schemes, upload documents, and ask questions in the language you are most
                comfortable with.
              </p>
            </RevealSection>

            <div className="mt-12 grid gap-5 md:grid-cols-3">
              {[
                {
                  lang: 'English',
                  sample: '“Check my eligibility for PM-KISAN and generate my checklist.”',
                  note: 'Full portal & AI assistant',
                },
                {
                  lang: 'हिन्दी (Hindi)',
                  sample: '“पीएम-किसान और आयुष्मान भारत के लिए मेरी पात्रता जांचें।”',
                  note: 'सरल हिन्दी मार्गदर्शन',
                },
                {
                  lang: 'తెలుగు (Telugu)',
                  sample: '“పీఎం-కిసాన్ మరియు ఆరోగ్య పథకాలకు నా అర్హతను తనిఖీ చేయండి.”',
                  note: 'సహజమైన తెలుగు సహాయం',
                },
              ].map((item) => (
                <RevealSection key={item.lang}>
                  <div className="rounded-2xl border border-[#B7C5A5] bg-[#E8EDDC]/65 p-6">
                    <p className="font-heading text-2xl font-bold text-[#293F30]">{item.lang}</p>
                    <p className="font-editorial italic mt-3 text-lg text-[#405B43]">
                      {item.sample}
                    </p>
                    <p className="mt-3 text-xs text-[#30352F]/75">{item.note}</p>
                  </div>
                </RevealSection>
              ))}
            </div>
          </div>
        </section>

        {/* SECTION G — FINAL CTA (Pale Sage) */}
        <section className="bg-[#DCE3C8] py-20 lg:py-24">
          <div className="mx-auto max-w-4xl px-4 text-center sm:px-6">
            <RevealSection className="space-y-6">
              <h2 className="font-heading text-4xl font-extrabold uppercase text-[#293F30] sm:text-6xl">
                Your Next Government Application Starts Here.
              </h2>
              <p className="mx-auto max-w-xl text-sm leading-relaxed text-[#30352F]">
                Create your free Citizen Vault, verify your eligibility in seconds, and prepare
                accurate applications with confidence.
              </p>
              <div className="flex flex-wrap justify-center gap-3.5 pt-2">
                <Link
                  to="/register"
                  className="inline-flex items-center gap-2 rounded-full bg-[#405B43] px-7 py-3.5 text-sm font-semibold text-[#F5F2E8] hover:bg-[#293F30] transition-colors"
                >
                  Get Started <ArrowRight className="h-4 w-4" />
                </Link>
                <Link
                  to="/schemes"
                  className="inline-flex items-center gap-2 rounded-full border border-[#405B43] bg-[#F5F2E8] px-7 py-3.5 text-sm font-semibold text-[#293F30] hover:bg-[#E8EDDC] transition-colors"
                >
                  Explore Schemes
                </Link>
              </div>
            </RevealSection>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  );
}
