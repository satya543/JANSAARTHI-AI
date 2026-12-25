import { ShieldCheck, Globe, Cpu } from 'lucide-react';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import { PageTransition } from '../components/animations/MotionPrimitives';
import { useLanguage } from '../context/LanguageContext';

export default function AboutPage() {
  const { t } = useLanguage();
  return (
    <div className="min-h-screen flex flex-col bg-[#070B0E] text-[#F1F5F9]">
      <Navbar />
      <PageTransition className="flex-1 mx-auto w-full max-w-6xl px-4 py-16 sm:px-6 lg:px-8 space-y-12">
        <div className="max-w-3xl space-y-4">
          <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#10B981]">
            {t.publicNav.about}
          </p>
          <h1 className="font-display text-4xl font-bold text-[#F1F5F9] sm:text-5xl">
            Civic Infrastructure Built for Every Indian Household
          </h1>
          <p className="text-base leading-relaxed text-[#94A3B8]">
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
              <div key={item.title} className="rounded-3xl border border-white/10 bg-[#121B20] p-7">
                <Icon className="h-6 w-6 text-[#10B981]" />
                <h2 className="font-heading mt-4 text-xl font-bold text-[#F1F5F9]">{item.title}</h2>
                <p className="mt-2 text-sm text-[#94A3B8]">{item.desc}</p>
              </div>
            );
          })}
        </div>
      </PageTransition>
      <Footer />
    </div>
  );
}
