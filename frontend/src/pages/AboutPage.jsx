import { ShieldCheck, Globe, Cpu } from 'lucide-react';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import { PageTransition } from '../components/animations/MotionPrimitives';
import { useLanguage } from '../context/LanguageContext';

export default function AboutPage() {
  const { t } = useLanguage();
  return (
    <div className="min-h-screen flex flex-col bg-[radial-gradient(ellipse_at_78%_4%,rgba(175,203,243,.26),transparent_38%),linear-gradient(135deg,#F8FBFF_0%,#EDF3FC_55%,#F5F9FF_100%)] text-[#172B4D]">
      <Navbar />
      <PageTransition className="flex-1 mx-auto w-full max-w-6xl px-4 py-16 sm:px-6 lg:px-8 space-y-12">
        <div className="max-w-3xl space-y-4">
          <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#4777B5]">
            {t.publicNav.about}
          </p>
          <h1 className="font-display text-4xl font-bold text-[#172B4D] sm:text-5xl">
            Civic Infrastructure Built for Every Indian Household
          </h1>
          <p className="text-base leading-relaxed text-[#526684]">
            JANSAARTHI-AI combines Jina v3 multilingual semantic retrieval, Gemini conversational
            reasoning, and Tesseract OCR so citizens can understand welfare schemes and prepare
            accurate applications in English, Hindi, or Telugu.
          </p>
        </div>

        <div className="grid gap-6 md:grid-cols-3">
          {[
            { icon: Globe, title: 'Three-Language Access', desc: 'Full English, हिन्दी, and తెలుగు navigation and AI guidance without losing official terminology.' },
            { icon: Cpu, title: 'Jina v3 + Gemini RAG', desc: '10,493+ schemes indexed with 1024-dimensional Jina embeddings and grounded citations.' },
            { icon: ShieldCheck, title: 'Privacy-First Vault', desc: 'Row-Level Security and private object storage keep citizen documents isolated.' },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <div key={item.title} className="rounded-3xl border border-[#D4E0F0] bg-white/90 p-7 shadow-[0_18px_45px_-38px_rgba(35,62,103,.32)]">
                <Icon className="h-6 w-6 text-[#4777B5]" />
                <h2 className="font-heading mt-4 text-xl font-bold text-[#172B4D]">{item.title}</h2>
                <p className="mt-2 text-sm text-[#526684]">{item.desc}</p>
              </div>
            );
          })}
        </div>
      </PageTransition>
      <Footer />
    </div>
  );
}
