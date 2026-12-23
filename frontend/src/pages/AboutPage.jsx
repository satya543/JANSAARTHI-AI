import { Link } from 'react-router-dom';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import { PageTransition, RevealSection } from '../components/animations/MotionPrimitives';
import trustEditorialImg from '../assets/trust-editorial.jpg';

export default function AboutPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[#F5F2E8]">
      <Navbar />
      <main className="flex-1">
        <PageTransition>
          <section className="bg-[#DCE3C8] border-b border-[#B7C5A5] py-16 lg:py-24">
            <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8 grid gap-10 lg:grid-cols-12 lg:items-center">
              <div className="lg:col-span-7 space-y-5">
                <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#405B43]">
                  About JANSAARTHI-AI
                </p>
                <h1 className="font-heading text-5xl font-extrabold uppercase text-[#293F30] sm:text-6xl">
                  Designed Around Citizen Dignity &amp; Clarity.
                </h1>
                <p className="text-base leading-relaxed text-[#30352F]">
                  Millions of Indian citizens qualify for public welfare programs yet struggle with
                  scattered portals, technical language, and missing document checklists.
                  JANSAARTHI-AI bridges this gap with calm, multilingual AI assistance.
                </p>
              </div>
              <div className="lg:col-span-5">
                <img
                  src={trustEditorialImg}
                  alt="Editorial representation of organized public service documents"
                  className="h-80 w-full rounded-[2rem] border border-[#B7C5A5] object-cover"
                />
              </div>
            </div>
          </section>

          <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6 lg:px-8 grid gap-6 md:grid-cols-3">
            {[
              {
                title: 'Privacy-First Vault',
                body: 'Citizen documents such as Aadhaar, Income, and Caste certificates are treated as sensitive PII with strict validation.',
              },
              {
                title: 'Official Grounding',
                body: 'We never replace official government portals. Every scheme links directly to its authoritative .gov.in source.',
              },
              {
                title: 'Inclusive Languages',
                body: 'Built from day one for English, Hindi, and Telugu speakers across urban and rural India.',
              },
            ].map((item) => (
              <RevealSection key={item.title}>
                <div className="h-full rounded-2xl border border-[#B7C5A5] bg-[#E8EDDC]/65 p-6">
                  <h2 className="font-heading text-2xl font-bold text-[#293F30]">{item.title}</h2>
                  <p className="mt-2 text-sm leading-relaxed text-[#30352F]">{item.body}</p>
                </div>
              </RevealSection>
            ))}
          </section>

          <section className="mx-auto max-w-6xl px-4 pb-16 sm:px-6 lg:px-8">
            <div className="rounded-3xl border border-[#B7C5A5] bg-[#DCE3C8] p-8 flex flex-wrap items-center justify-between gap-4">
              <div>
                <h2 className="font-heading text-3xl font-bold text-[#293F30]">
                  Ready to explore schemes for your household?
                </h2>
                <p className="text-sm text-[#30352F]">
                  Run an eligibility check or ask our AI assistant in your preferred language.
                </p>
              </div>
              <Link
                to="/eligibility"
                className="rounded-full bg-[#405B43] px-6 py-3 text-sm font-semibold text-[#F5F2E8] hover:bg-[#293F30]"
              >
                Check Eligibility
              </Link>
            </div>
          </section>
        </PageTransition>
      </main>
      <Footer />
    </div>
  );
}
