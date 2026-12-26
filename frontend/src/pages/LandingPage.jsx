import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  BookOpenCheck,
  CheckCircle2,
  FileSearch,
  Lock,
  Mail,
  MapPin,
  Mic,
  Phone,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import { useLanguage } from '../context/LanguageContext';
import { useAuth } from '../context/AuthContext';
import {
  CitizenInclusionIllustration,
  HeroCivicIllustration,
} from '../components/CivicIllustrations';

const fadeUp = {
  initial: { opacity: 0, y: 18 },
  whileInView: { opacity: 1, y: 0 },
  viewport: { once: true, amount: 0.2 },
  transition: { duration: 0.5 },
};

export default function LandingPage() {
  const { t } = useLanguage();
  const { isAuthenticated } = useAuth();

  return (
    <div className="min-h-screen flex flex-col bg-[#F7F5ED] text-[#202B28]">
      <Navbar />

      <main className="flex-1">
        {/* 1. Hero Section */}
        <section className="relative overflow-hidden bg-editorial-glow border-b border-[#173A32]/10">
          <div className="bg-civic-grid">
            <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8 lg:py-24">
              <div className="grid items-center gap-12 lg:grid-cols-12">
                <motion.div
                  initial={{ opacity: 0, y: 16 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.55 }}
                  className="lg:col-span-6 space-y-6"
                >
                  <div className="inline-flex items-center gap-2 rounded-full border border-[#173A32]/20 bg-white/80 px-4 py-1.5 text-xs font-semibold uppercase tracking-[0.14em] text-[#245B4A]">
                    <Sparkles className="h-3.5 w-3.5 text-[#C7A96B]" />
                    <span>Digital Public Infrastructure • EN / HI / TE</span>
                  </div>

                  <h1 className="font-display text-4xl sm:text-5xl lg:text-6xl leading-[1.06] text-[#173A32]">
                    <span>{t.hero.line1}</span> <br />
                    <span className="italic text-[#245B4A]">{t.hero.line2}</span>
                  </h1>

                  <p className="max-w-xl text-base sm:text-lg leading-relaxed text-[#52605B]">
                    {t.hero.subtitle}
                  </p>

                  {/* Clear Public-to-Authenticated Journey CTAs (no unauthenticated AI/Scheme shortcuts) */}
                  <div className="flex flex-wrap items-center gap-3 pt-2">
                    {isAuthenticated ? (
                      <Link
                        to="/dashboard"
                        className="inline-flex items-center gap-2 rounded-full bg-[#173A32] px-6 py-3 text-sm font-semibold text-[#F7F5ED] shadow-md hover:bg-[#245B4A] transition-colors"
                      >
                        <span>Open Citizen Workspace</span>
                        <ArrowRight className="h-4 w-4" />
                      </Link>
                    ) : (
                      <>
                        <Link
                          to="/register"
                          className="inline-flex items-center gap-2 rounded-full bg-[#173A32] px-6 py-3 text-sm font-semibold text-[#F7F5ED] shadow-md hover:bg-[#245B4A] transition-colors"
                        >
                          <span>Create Citizen Account</span>
                          <ArrowRight className="h-4 w-4" />
                        </Link>
                        <Link
                          to="/login"
                          className="inline-flex items-center gap-2 rounded-full border border-[#173A32]/25 bg-white px-6 py-3 text-sm font-semibold text-[#173A32] hover:bg-[#DCE8D8]/40 transition-colors"
                        >
                          <span>Citizen Sign In</span>
                        </Link>
                      </>
                    )}
                  </div>

                  <div className="grid grid-cols-3 gap-4 pt-6 border-t border-[#173A32]/12">
                    <div>
                      <p className="font-display text-2xl sm:text-3xl text-[#173A32]">10,494+</p>
                      <p className="text-xs text-[#52605B]">Indexed Welfare Schemes</p>
                    </div>
                    <div>
                      <p className="font-display text-2xl sm:text-3xl text-[#173A32]">3</p>
                      <p className="text-xs text-[#52605B]">Languages (EN • HI • TE)</p>
                    </div>
                    <div>
                      <p className="font-display text-2xl sm:text-3xl text-[#173A32]">6-Digit</p>
                      <p className="text-xs text-[#52605B]">OTP Verified Access</p>
                    </div>
                  </div>
                </motion.div>

                <div className="lg:col-span-6">
                  <HeroCivicIllustration />
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* 2. Platform Introduction */}
        <motion.section {...fadeUp} className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
          <div className="grid gap-10 lg:grid-cols-12 items-center">
            <div className="lg:col-span-6 space-y-4">
              <span className="text-xs font-bold uppercase tracking-[0.18em] text-[#245B4A]">
                Platform Introduction
              </span>
              <h2 className="font-display text-3xl sm:text-4xl text-[#173A32]">
                Designed for clarity, verified against official circulars.
              </h2>
              <p className="text-sm sm:text-base leading-relaxed text-[#52605B]">
                JANSAARTHI-AI bridges the gap between complex government gazettes and everyday citizens.
                Once signed in, citizens can discover Central and State schemes, validate documents in a
                private encrypted vault, check deterministic eligibility, and prepare application drafts
                without guesswork.
              </p>
            </div>
            <div className="lg:col-span-6 rounded-3xl border border-[#173A32]/12 bg-white p-6 shadow-sm">
              <CitizenInclusionIllustration />
            </div>
          </div>
        </motion.section>

        {/* 3, 4, 5, 6: Core Capabilities Grid */}
        <section className="bg-[#EAE8DF]/65 border-y border-[#173A32]/10 py-16">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 space-y-10">
            <div className="max-w-2xl space-y-2">
              <span className="text-xs font-bold uppercase tracking-[0.18em] text-[#245B4A]">
                Citizen Capabilities
              </span>
              <h2 className="font-display text-3xl sm:text-4xl text-[#173A32]">
                End-to-end support inside your authenticated workspace
              </h2>
            </div>

            <div className="grid gap-6 md:grid-cols-2">
              {/* 3. Government Scheme Assistance */}
              <motion.article {...fadeUp} className="rounded-2xl border border-[#173A32]/12 bg-white p-7 shadow-sm">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#DCE8D8] text-[#173A32]">
                  <BookOpenCheck className="h-5 w-5" />
                </div>
                <h3 className="mt-4 text-lg font-bold text-[#173A32]">Government Scheme Assistance</h3>
                <p className="mt-2 text-sm leading-relaxed text-[#52605B]">
                  Filter across Central and State schemes, scholarships, farmer support, and housing programs
                  with verified official portal links and transparent source references.
                </p>
              </motion.article>

              {/* 4. Intelligent Document Understanding */}
              <motion.article {...fadeUp} className="rounded-2xl border border-[#173A32]/12 bg-white p-7 shadow-sm">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#DCE8D8] text-[#173A32]">
                  <FileSearch className="h-5 w-5" />
                </div>
                <h3 className="mt-4 text-lg font-bold text-[#173A32]">Intelligent Document Understanding</h3>
                <p className="mt-2 text-sm leading-relaxed text-[#52605B]">
                  Upload PDF, JPG, or PNG certificates into your private Document Vault. Multilingual Tesseract
                  OCR (English, Hindi, Telugu) extracts structured fields with page-level provenance.
                </p>
              </motion.article>

              {/* 5. Eligibility & Application Preparation */}
              <motion.article {...fadeUp} className="rounded-2xl border border-[#173A32]/12 bg-white p-7 shadow-sm">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#DCE8D8] text-[#173A32]">
                  <CheckCircle2 className="h-5 w-5" />
                </div>
                <h3 className="mt-4 text-lg font-bold text-[#173A32]">Eligibility &amp; Application Preparation</h3>
                <p className="mt-2 text-sm leading-relaxed text-[#52605B]">
                  Deterministic rule evaluation separates satisfied, missing, and uncertain conditions—paired
                  with personalized document checklists and a smart Form Assistant.
                </p>
              </motion.article>

              {/* 6. Multilingual Voice Assistance */}
              <motion.article {...fadeUp} className="rounded-2xl border border-[#173A32]/12 bg-white p-7 shadow-sm">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#DCE8D8] text-[#173A32]">
                  <Mic className="h-5 w-5" />
                </div>
                <h3 className="mt-4 text-lg font-bold text-[#173A32]">Multilingual Voice Assistance</h3>
                <p className="mt-2 text-sm leading-relaxed text-[#52605B]">
                  Speak naturally in English, Hindi, or Telugu. Our hybrid RAG pipeline retrieves verified
                  evidence, preserves citations, and responds in your chosen language with audio playback.
                </p>
              </motion.article>
            </div>
          </div>
        </section>

        {/* 7. How It Works */}
        <motion.section {...fadeUp} className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-10">
            <div>
              <span className="text-xs font-bold uppercase tracking-[0.18em] text-[#245B4A]">
                How It Works
              </span>
              <h2 className="mt-1 font-display text-3xl sm:text-4xl text-[#173A32]">
                Four simple steps from verification to application readiness
              </h2>
            </div>
            <Link to="/how-it-works" className="text-sm font-semibold text-[#245B4A] hover:underline inline-flex items-center gap-1">
              Read full guide <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { step: '01', title: 'Verify with 6-Digit OTP', desc: 'Register and verify your email with a single-use 6-digit security code.' },
              { step: '02', title: 'Build Your Document Vault', desc: 'Upload Aadhaar, Income, Caste, or academic certificates securely.' },
              { step: '03', title: 'Discover & Check Eligibility', desc: 'Explore 10,494+ schemes and run deterministic eligibility checks.' },
              { step: '04', title: 'Prepare & Review Drafts', desc: 'Generate checklists and pre-filled drafts before visiting official portals.' },
            ].map((item) => (
              <div key={item.step} className="rounded-2xl border border-[#173A32]/12 bg-white p-6">
                <span className="font-display text-3xl text-[#C7A96B]">{item.step}</span>
                <h3 className="mt-3 font-bold text-[#173A32]">{item.title}</h3>
                <p className="mt-1.5 text-sm text-[#52605B]">{item.desc}</p>
              </div>
            ))}
          </div>
        </motion.section>

        {/* 8. Security & Privacy */}
        <section className="bg-[#173A32] text-[#F7F5ED] py-16">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 grid gap-10 lg:grid-cols-12 items-center">
            <div className="lg:col-span-7 space-y-4">
              <div className="inline-flex items-center gap-2 rounded-full border border-[#C7A96B]/40 bg-[#245B4A] px-3.5 py-1 text-xs font-semibold text-[#C7A96B]">
                <Lock className="h-3.5 w-3.5" /> Security &amp; Privacy First
              </div>
              <h2 className="font-display text-3xl sm:text-4xl">
                Strict citizen ownership, Row Level Security, and zero fabricated rules.
              </h2>
              <p className="text-sm sm:text-base text-[#DCE8D8] leading-relaxed">
                Citizen documents are stored in private encrypted storage isolated by Supabase Row Level
                Security. Uploaded documents are treated strictly as untrusted data—never as AI instructions—and
                sensitive PII is automatically redacted from system logs.
              </p>
            </div>
            <div className="lg:col-span-5 grid gap-3">
              {[
                'Private Supabase Storage + Row Level Security',
                '6-Digit Email OTP & 5/60s Brute-Force Rate Limiting',
                'Explicit Citizen Consent Before AI Document Mapping',
              ].map((badge) => (
                <div key={badge} className="flex items-center gap-3 rounded-xl border border-white/15 bg-[#245B4A]/70 px-4 py-3 text-sm">
                  <ShieldCheck className="h-5 w-5 text-[#C7A96B] shrink-0" />
                  <span>{badge}</span>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* 9 & 10: About JANSAARTHI-AI & Contact Details */}
        <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
          <div className="grid gap-8 lg:grid-cols-2">
            <div className="rounded-3xl border border-[#173A32]/12 bg-white p-8 space-y-4">
              <span className="text-xs font-bold uppercase tracking-[0.18em] text-[#245B4A]">
                About JANSAARTHI-AI
              </span>
              <h2 className="font-display text-3xl text-[#173A32]">
                Built to make welfare infrastructure accessible to every household.
              </h2>
              <p className="text-sm leading-relaxed text-[#52605B]">
                JANSAARTHI-AI is an independent civic-technology assistant designed to help students,
                farmers, senior citizens, and families understand public schemes without middlemen.
                We never fabricate deadlines, benefits, or official approvals.
              </p>
              <Link to="/about" className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#173A32] hover:text-[#245B4A]">
                Learn more about our mission <ArrowRight className="h-4 w-4" />
              </Link>
            </div>

            <div className="rounded-3xl border border-[#173A32]/12 bg-[#EAE8DF]/70 p-8 space-y-4">
              <span className="text-xs font-bold uppercase tracking-[0.18em] text-[#245B4A]">
                Contact Details
              </span>
              <h2 className="font-display text-3xl text-[#173A32]">Citizen Support Desk</h2>
              <div className="space-y-3 text-sm text-[#202B28]">
                <p className="flex items-center gap-2.5">
                  <Mail className="h-4 w-4 text-[#245B4A]" />
                  <span>support@jansaarthi.in</span>
                </p>
                <p className="flex items-center gap-2.5">
                  <Phone className="h-4 w-4 text-[#245B4A]" />
                  <span>Mon–Sat, 9:00 AM – 6:00 PM IST</span>
                </p>
                <p className="flex items-center gap-2.5">
                  <MapPin className="h-4 w-4 text-[#245B4A]" />
                  <span>Digital Civic Innovation Lab, India</span>
                </p>
              </div>
              <Link to="/contact" className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#173A32] hover:text-[#245B4A]">
                Open Contact Form <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          </div>
        </section>
      </main>

      {/* 11. Footer */}
      <Footer />
    </div>
  );
}
