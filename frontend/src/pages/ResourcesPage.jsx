import { ExternalLink } from 'lucide-react';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import { PageTransition, RevealSection } from '../components/animations/MotionPrimitives';

const FAQS = [
  {
    q: 'Is JANSAARTHI-AI an official government portal?',
    a: 'JANSAARTHI-AI is an AI-powered citizen assistance and preparation platform. It helps you understand schemes, check eligibility, and organize documents before submitting on official .gov.in portals.',
  },
  {
    q: 'Which languages are supported?',
    a: 'You can switch the interface and AI Assistant between English, Hindi (हिन्दी), and Telugu (తెలుగు) at any time.',
  },
  {
    q: 'What document formats can I upload?',
    a: 'You can upload PDF, JPG, and PNG files up to 10 MB per document, including Aadhaar, PAN, Income, Caste, Ration Card, and Landholding records.',
  },
  {
    q: 'How does the AI Assistant verify its answers?',
    a: 'Responses include source citations referencing official .gov.in guidelines and your own uploaded Citizen Vault records.',
  },
];

export default function ResourcesPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[#F5F2E8]">
      <Navbar />
      <main className="flex-1">
        <PageTransition>
          <section className="bg-[#DCE3C8] border-b border-[#B7C5A5] py-16">
            <div className="mx-auto max-w-5xl px-4 sm:px-6 lg:px-8">
              <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#405B43]">
                Resources &amp; FAQ
              </p>
              <h1 className="font-heading mt-2 text-5xl font-extrabold uppercase text-[#293F30] sm:text-6xl">
                Answers, Official Links &amp; Citizen Policies.
              </h1>
            </div>
          </section>

          <section className="mx-auto max-w-5xl px-4 py-14 sm:px-6 lg:px-8 space-y-12">
            <div className="space-y-4">
              <h2 className="font-heading text-3xl font-bold text-[#293F30]">
                Frequently Asked Questions
              </h2>
              <div className="grid gap-4 md:grid-cols-2">
                {FAQS.map((item) => (
                  <RevealSection key={item.q}>
                    <div className="h-full rounded-2xl border border-[#B7C5A5] bg-[#E8EDDC]/60 p-5">
                      <h3 className="font-heading text-xl font-bold text-[#293F30]">{item.q}</h3>
                      <p className="mt-2 text-sm leading-relaxed text-[#30352F]">{item.a}</p>
                    </div>
                  </RevealSection>
                ))}
              </div>
            </div>

            <div className="rounded-2xl border border-[#B7C5A5] bg-[#DCE3C8]/55 p-6 space-y-3">
              <h2 className="font-heading text-2xl font-bold text-[#293F30]">
                Official Government Directories
              </h2>
              <div className="flex flex-wrap gap-4 text-sm font-semibold text-[#405B43]">
                <a
                  href="https://www.myscheme.gov.in/"
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 hover:underline"
                >
                  myScheme.gov.in <ExternalLink className="h-3.5 w-3.5" />
                </a>
                <a
                  href="https://www.india.gov.in/"
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 hover:underline"
                >
                  India.gov.in <ExternalLink className="h-3.5 w-3.5" />
                </a>
                <a
                  href="https://www.digilocker.gov.in/"
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 hover:underline"
                >
                  DigiLocker <ExternalLink className="h-3.5 w-3.5" />
                </a>
              </div>
            </div>
          </section>
        </PageTransition>
      </main>
      <Footer />
    </div>
  );
}
