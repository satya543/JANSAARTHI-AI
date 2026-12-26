import { useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  Bot,
  CheckCircle2,
  ChevronDown,
  Compass,
  FileLock2,
  Languages,
  Lock,
  Mail,
  MapPin,
  Mic,
  Phone,
  Scale,
  ShieldCheck,
} from 'lucide-react';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import { useLanguage } from '../context/LanguageContext';
import { useAuth } from '../context/AuthContext';
import { EditorialPublicInfraIllustration } from '../components/CivicIllustrations';

const FAQS = [
  {
    q: 'Does JANSAARTHI-AI submit government applications automatically?',
    a: 'No. JANSAARTHI-AI prepares verified checklists, maps your uploaded documents with page references, and exports structured drafts. You always review and submit on the official .gov.in portal.',
  },
  {
    q: 'How is my personal document privacy protected?',
    a: 'Documents are stored in private Supabase Storage isolated by Row Level Security (RLS). Uploaded text is treated strictly as untrusted data, never as AI instructions, and PII is redacted from system logs.',
  },
  {
    q: 'Which languages are supported for voice and AI answers?',
    a: 'English, Hindi (हिन्दी), and Telugu (తెలుగు) are supported across the UI, OCR extraction, hybrid RAG retrieval, and voice assistant.',
  },
  {
    q: 'Why is 6-digit Email OTP verification required during registration?',
    a: 'Email OTP ensures every citizen vault belongs to a verified email owner and prevents automated abuse, paired with 5-attempts/60s rate limiting.',
  },
];

const LANG_PREVIEWS = {
  en: {
    label: 'English',
    sampleQ: 'Am I eligible for PM-KISAN support?',
    sampleA: 'PM-KISAN provides ₹6,000 per year in three installments of ₹2,000 to eligible landholding farmer families. Verify land records on pmkisan.gov.in.',
  },
  hi: {
    label: 'हिन्दी',
    sampleQ: 'क्या मैं पीएम-किसान योजना के लिए पात्र हूँ?',
    sampleA: 'पीएम-किसान योजना के अंतर्गत पात्र किसान परिवारों को ₹6,000 प्रति वर्ष तीन किस्तों में प्रदान किए जाते हैं। आधिकारिक पोर्टल पर विवरण सत्यापित करें।',
  },
  te: {
    label: 'తెలుగు',
    sampleQ: 'పీఎం-కిసాన్ పథకానికి నేను అర్హుడినా?',
    sampleA: 'పీఎం-కిసాన్ పథకం కింద అర్హులైన రైతు కుటుంబాలకు సంవత్సరానికి ₹6,000 మూడు విడతల్లో అందుతుంది. అధికారిక పోర్టల్‌లో వివరాలు నిర్ధారించుకోండి.',
  },
};

export default function LandingPage() {
  const { t } = useLanguage();
  const { isAuthenticated } = useAuth();
  const [openFaq, setOpenFaq] = useState(0);
  const [previewLang, setPreviewLang] = useState('en');

  return (
    <div className="min-h-screen flex flex-col bg-[#F8F6EF] text-[#202A27]">
      <Navbar />

      <main className="flex-1">
        {/* 1-4. Editorial Split Hero + Original Civic Illustration */}
        <section className="border-b border-[#173B32]/12 bg-[#F8F6EF]">
          <div className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8 lg:py-20">
            <div className="grid items-center gap-12 lg:grid-cols-12">
              <motion.div
                initial={{ opacity: 0, y: 14 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5 }}
                className="lg:col-span-6 space-y-6"
              >
                <div className="inline-flex items-center gap-2 rounded-full border border-[#173B32]/20 bg-white px-4 py-1.5 font-mono text-[11px] font-medium uppercase tracking-[0.15em] text-[#173B32]">
                  <span className="h-2 w-2 rounded-full bg-[#B99B5C]" />
                  <span>Indian Civic Infrastructure • EN / HI / TE</span>
                </div>

                <h1 className="font-display text-4xl sm:text-5xl lg:text-[3.5rem] leading-[1.06] text-[#173B32]">
                  <span>{t.hero.line1}</span> <br />
                  <span className="italic text-[#82977E]">{t.hero.line2}</span>
                </h1>

                <p className="max-w-xl text-base leading-relaxed text-[#5A6661]">
                  {t.hero.subtitle}
                </p>

                <div className="flex flex-wrap items-center gap-3 pt-1">
                  {isAuthenticated ? (
                    <Link
                      to="/dashboard"
                      className="inline-flex items-center gap-2 rounded-full bg-[#173B32] px-7 py-3.5 text-sm font-semibold text-[#F8F6EF] hover:bg-[#102B25] transition-colors"
                    >
                      <span>Open Citizen Workspace</span>
                      <ArrowRight className="h-4 w-4" />
                    </Link>
                  ) : (
                    <>
                      <Link
                        to="/register"
                        className="inline-flex items-center gap-2 rounded-full bg-[#173B32] px-7 py-3.5 text-sm font-semibold text-[#F8F6EF] hover:bg-[#102B25] transition-colors"
                      >
                        <span>Register with Email OTP</span>
                        <ArrowRight className="h-4 w-4" />
                      </Link>
                      <Link
                        to="/login"
                        className="inline-flex items-center gap-2 rounded-full border border-[#173B32]/25 bg-white px-7 py-3.5 text-sm font-semibold text-[#173B32] hover:bg-[#E8E6DC] transition-colors"
                      >
                        <span>Citizen Sign In</span>
                      </Link>
                    </>
                  )}
                </div>

                {/* 5. Verified Platform Statistics Strip */}
                <div className="grid grid-cols-3 gap-4 pt-6 border-t border-[#173B32]/12">
                  <div>
                    <p className="font-display text-3xl text-[#173B32]">10,494</p>
                    <p className="font-mono text-[11px] uppercase tracking-wider text-[#5A6661]">Indexed Schemes</p>
                  </div>
                  <div>
                    <p className="font-display text-3xl text-[#173B32]">624</p>
                    <p className="font-mono text-[11px] uppercase tracking-wider text-[#5A6661]">Scholarships</p>
                  </div>
                  <div>
                    <p className="font-display text-3xl text-[#173B32]">3</p>
                    <p className="font-mono text-[11px] uppercase tracking-wider text-[#5A6661]">Languages</p>
                  </div>
                </div>
              </motion.div>

              <div className="lg:col-span-6">
                <EditorialPublicInfraIllustration />
              </div>
            </div>
          </div>
        </section>

        {/* 6. Citizen Problem & Solution Band */}
        <section className="bg-[#173B32] text-[#F8F6EF] py-16">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 grid gap-10 lg:grid-cols-12 items-center">
            <div className="lg:col-span-5 space-y-3">
              <p className="font-mono text-xs uppercase tracking-[0.18em] text-[#B99B5C]">
                The Citizen Challenge
              </p>
              <h2 className="font-display text-3xl sm:text-4xl">
                Welfare rules shouldn’t require a middleman to understand.
              </h2>
            </div>
            <div className="lg:col-span-7 grid gap-4 sm:grid-cols-2">
              <div className="rounded-2xl border border-white/15 bg-white/5 p-5">
                <p className="font-mono text-xs uppercase text-[#B99B5C]">Before</p>
                <p className="mt-2 text-sm text-[#E8E6DC]">
                  Scattered PDFs, English-only circulars, unclear income cutoffs, and repeated trips for missing certificates.
                </p>
              </div>
              <div className="rounded-2xl border border-[#B99B5C]/40 bg-[#245B4A]/60 p-5">
                <p className="font-mono text-xs uppercase text-[#B99B5C]">With JANSAARTHI-AI</p>
                <p className="mt-2 text-sm text-white">
                  Deterministic rule checks, a private OCR vault, source-cited answers in EN/HI/TE, and ready-to-apply checklists.
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* 7-10. Four Pillar Showcases */}
        <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8 space-y-10">
          <div className="max-w-2xl">
            <p className="font-mono text-xs uppercase tracking-[0.18em] text-[#82977E]">
              Authenticated Citizen Workspace
            </p>
            <h2 className="font-display mt-1 text-3xl sm:text-4xl text-[#173B32]">
              Built for accuracy, grounded in official records
            </h2>
          </div>

          <div className="grid gap-6 md:grid-cols-2">
            {[
              {
                icon: Compass,
                tag: '01 • SCHEME DISCOVERY',
                title: '10,494+ Central & State Schemes',
                desc: 'Filter by state, district, beneficiary category, income, and scholarship tier with direct links to official portals.',
              },
              {
                icon: Bot,
                tag: '02 • HYBRID RAG & VOICE',
                title: 'Multilingual AI Copilot',
                desc: 'Powered by Jina v3 1024-dim vectors, cross-encoder reranking, and Gemini with strict source citations.',
              },
              {
                icon: FileLock2,
                tag: '03 • PRIVATE VAULT & OCR',
                title: 'Tesseract OCR + Smart Apply',
                desc: 'Extract fields from PDFs and certificates in English, Hindi, and Telugu, then map them into editable drafts.',
              },
              {
                icon: Scale,
                tag: '04 • DETERMINISTIC ENGINE',
                title: 'Transparent Eligibility Rules',
                desc: 'Dynamic beneficiary forms (Student, Farmer, Woman, Senior Citizen) separate met, unmet, and missing conditions.',
              },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <div key={item.tag} className="rounded-3xl border border-[#173B32]/12 bg-white p-7 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-[11px] font-semibold tracking-wider text-[#82977E]">
                      {item.tag}
                    </span>
                    <Icon className="h-5 w-5 text-[#173B32]" />
                  </div>
                  <h3 className="font-display text-2xl text-[#173B32]">{item.title}</h3>
                  <p className="text-sm leading-relaxed text-[#5A6661]">{item.desc}</p>
                </div>
              );
            })}
          </div>
        </section>

        {/* 11. Three-Step How It Works */}
        <section className="bg-[#E8E6DC]/65 border-y border-[#173B32]/10 py-16">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 space-y-8">
            <div className="flex flex-wrap items-end justify-between gap-4">
              <div>
                <p className="font-mono text-xs uppercase tracking-[0.18em] text-[#82977E]">How It Works</p>
                <h2 className="font-display mt-1 text-3xl sm:text-4xl text-[#173B32]">
                  Three verified steps from signup to submission readiness
                </h2>
              </div>
              <Link to="/how-it-works" className="text-xs font-semibold text-[#173B32] underline">
                View full walkthrough
              </Link>
            </div>
            <div className="grid gap-6 md:grid-cols-3">
              {[
                { step: 'STEP 01', title: 'Verify Email with 6-Digit OTP', desc: 'Create your account and confirm ownership via a single-use 6-digit code sent to your inbox.' },
                { step: 'STEP 02', title: 'Upload Documents & Check Rules', desc: 'Add certificates to your private RLS-protected vault and run deterministic eligibility checks.' },
                { step: 'STEP 03', title: 'Generate Checklist & Draft', desc: 'Review missing documents, prepare your Smart Apply draft, and apply on the official portal.' },
              ].map((s) => (
                <div key={s.step} className="rounded-2xl border border-[#173B32]/12 bg-white p-6 space-y-2">
                  <p className="font-mono text-xs font-semibold text-[#B99B5C]">{s.step}</p>
                  <h3 className="text-lg font-bold text-[#173B32]">{s.title}</h3>
                  <p className="text-sm text-[#5A6661]">{s.desc}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* 12. Interactive Multilingual Preview */}
        <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
          <div className="rounded-3xl border border-[#173B32]/14 bg-white p-6 sm:p-10 grid gap-8 lg:grid-cols-12 items-center">
            <div className="lg:col-span-5 space-y-4">
              <div className="inline-flex items-center gap-2 text-xs font-mono uppercase tracking-wider text-[#82977E]">
                <Languages className="h-4 w-4 text-[#173B32]" /> Multilingual Experience
              </div>
              <h2 className="font-display text-3xl text-[#173B32]">
                Ask in your language. Receive grounded citations.
              </h2>
              <div className="flex flex-wrap gap-2 pt-2">
                {Object.entries(LANG_PREVIEWS).map(([code, item]) => (
                  <button
                    key={code}
                    type="button"
                    onClick={() => setPreviewLang(code)}
                    className={`rounded-full px-4 py-2 text-xs font-semibold transition-colors ${
                      previewLang === code
                        ? 'bg-[#173B32] text-[#F8F6EF]'
                        : 'border border-[#173B32]/20 bg-[#F8F6EF] text-[#173B32]'
                    }`}
                  >
                    {item.label}
                  </button>
                ))}
              </div>
            </div>
            <div className="lg:col-span-7 rounded-2xl border border-[#173B32]/12 bg-[#F8F6EF] p-6 space-y-4">
              <div className="flex items-center gap-2 text-xs font-mono text-[#5A6661]">
                <Mic className="h-3.5 w-3.5 text-[#173B32]" /> CITIZEN QUERY ({LANG_PREVIEWS[previewLang].label})
              </div>
              <p className="font-semibold text-[#173B32]">{LANG_PREVIEWS[previewLang].sampleQ}</p>
              <div className="rounded-xl bg-white border border-[#173B32]/10 p-4 text-sm leading-relaxed text-[#202A27]">
                {LANG_PREVIEWS[previewLang].sampleA}
              </div>
            </div>
          </div>
        </section>

        {/* 13. Privacy & Security */}
        <section className="bg-[#102B25] text-[#F8F6EF] py-14">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
            <div className="space-y-2 max-w-2xl">
              <div className="inline-flex items-center gap-2 font-mono text-xs uppercase tracking-wider text-[#B99B5C]">
                <Lock className="h-3.5 w-3.5" /> Security &amp; Data Sovereignty
              </div>
              <h2 className="font-display text-3xl">Private Supabase Storage, Row Level Security, and Anti-Injection</h2>
            </div>
            <div className="flex flex-wrap gap-3 text-xs">
              {['6-Digit Email OTP', '5/60s Rate Limiting', 'ES256 JWKS Auth'].map((b) => (
                <span key={b} className="inline-flex items-center gap-1.5 rounded-full border border-white/20 bg-white/10 px-4 py-2">
                  <ShieldCheck className="h-3.5 w-3.5 text-[#B99B5C]" /> {b}
                </span>
              ))}
            </div>
          </div>
        </section>

        {/* 14. Interactive FAQ Accordion */}
        <section className="mx-auto max-w-4xl px-4 py-16 sm:px-6 lg:px-8 space-y-6">
          <div className="text-center space-y-2">
            <p className="font-mono text-xs uppercase tracking-[0.18em] text-[#82977E]">FAQ</p>
            <h2 className="font-display text-3xl text-[#173B32]">Frequently Asked Questions</h2>
          </div>
          <div className="space-y-3">
            {FAQS.map((item, idx) => (
              <div key={item.q} className="rounded-2xl border border-[#173B32]/12 bg-white overflow-hidden">
                <button
                  type="button"
                  onClick={() => setOpenFaq(openFaq === idx ? -1 : idx)}
                  className="w-full flex items-center justify-between px-6 py-4 text-left text-sm font-semibold text-[#173B32]"
                >
                  <span>{item.q}</span>
                  <ChevronDown className={`h-4 w-4 transition-transform ${openFaq === idx ? 'rotate-180' : ''}`} />
                </button>
                {openFaq === idx && (
                  <div className="px-6 pb-4 text-sm text-[#5A6661] leading-relaxed">{item.a}</div>
                )}
              </div>
            ))}
          </div>
        </section>

        {/* 15. Contact Section */}
        <section className="mx-auto max-w-7xl px-4 pb-16 sm:px-6 lg:px-8">
          <div className="rounded-3xl border border-[#173B32]/12 bg-[#E8E6DC]/70 p-8 flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
            <div className="space-y-2">
              <p className="font-mono text-xs uppercase tracking-[0.18em] text-[#82977E]">Contact Details</p>
              <h2 className="font-display text-3xl text-[#173B32]">Citizen Support Desk</h2>
              <div className="flex flex-wrap gap-5 pt-1 text-sm text-[#202A27]">
                <span className="inline-flex items-center gap-2"><Mail className="h-4 w-4 text-[#173B32]" /> support@jansaarthi.in</span>
                <span className="inline-flex items-center gap-2"><Phone className="h-4 w-4 text-[#173B32]" /> Mon–Sat, 9 AM – 6 PM IST</span>
                <span className="inline-flex items-center gap-2"><MapPin className="h-4 w-4 text-[#173B32]" /> India</span>
              </div>
            </div>
            <Link
              to="/contact"
              className="inline-flex items-center gap-2 rounded-full bg-[#173B32] px-6 py-3 text-xs font-semibold text-[#F8F6EF] hover:bg-[#102B25]"
            >
              <CheckCircle2 className="h-4 w-4 text-[#B99B5C]" /> Open Contact Page
            </Link>
          </div>
        </section>
      </main>

      {/* 16. Footer */}
      <Footer />
    </div>
  );
}
