import { Link } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import { PageTransition, RevealSection } from '../components/animations/MotionPrimitives';

const STEPS = [
  {
    num: '01',
    title: 'Discover a service.',
    detail:
      'Browse Central and State government schemes filtered by category, state, or life event. Every listing links directly to its official .gov.in source.',
  },
  {
    num: '02',
    title: 'Understand eligibility.',
    detail:
      'Use our transparent Eligibility Wizard to see exactly which rules you satisfy and what criteria or income thresholds apply.',
  },
  {
    num: '03',
    title: 'Prepare documents.',
    detail:
      'Upload Aadhaar, Income, Caste, or Landholding certificates. JANSAARTHI-AI runs OCR extraction and generates a personalized checklist.',
  },
  {
    num: '04',
    title: 'Complete application.',
    detail:
      'Auto-fill verified fields in the Smart Application Copilot so your final submission on the official portal is accurate and complete.',
  },
  {
    num: '05',
    title: 'Track preparation.',
    detail:
      'Monitor application stages, nodal verification milestones, and keep all certificates archived in your Citizen Document History.',
  },
];

export default function HowItWorksPage() {
  return (
    <div className="min-h-screen flex flex-col bg-[#F5F2E8]">
      <Navbar />
      <main className="flex-1">
        <PageTransition>
          <section className="bg-[#DCE3C8] border-b border-[#B7C5A5] py-16 lg:py-24">
            <div className="mx-auto max-w-5xl px-4 sm:px-6 lg:px-8">
              <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#405B43]">
                How It Works
              </p>
              <h1 className="font-heading mt-3 text-5xl font-extrabold uppercase text-[#293F30] sm:text-6xl">
                A Calm, Structured Path Through Public Services.
              </h1>
              <p className="mt-4 max-w-2xl text-base text-[#30352F]">
                From understanding scheme rules to organizing certificates, JANSAARTHI-AI guides
                every step without jargon.
              </p>
            </div>
          </section>

          <section className="mx-auto max-w-5xl px-4 py-16 sm:px-6 lg:px-8 space-y-5">
            {STEPS.map((step) => (
              <RevealSection key={step.num}>
                <div className="grid gap-4 rounded-2xl border border-[#B7C5A5] bg-[#E8EDDC]/60 p-6 sm:grid-cols-12 sm:items-center">
                  <div className="sm:col-span-2">
                    <span className="font-heading text-4xl font-extrabold text-[#405B43]">
                      {step.num}
                    </span>
                  </div>
                  <div className="sm:col-span-10">
                    <h2 className="font-heading text-2xl font-bold text-[#293F30]">{step.title}</h2>
                    <p className="mt-1.5 text-sm leading-relaxed text-[#30352F]">{step.detail}</p>
                  </div>
                </div>
              </RevealSection>
            ))}

            <div className="pt-6 flex flex-wrap gap-3">
              <Link
                to="/eligibility"
                className="inline-flex items-center gap-2 rounded-full bg-[#405B43] px-6 py-3 text-sm font-semibold text-[#F5F2E8] hover:bg-[#293F30]"
              >
                Start Eligibility Check <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/schemes"
                className="inline-flex items-center gap-2 rounded-full border border-[#405B43] px-6 py-3 text-sm font-semibold text-[#293F30] hover:bg-[#DCE3C8]"
              >
                Explore Schemes
              </Link>
            </div>
          </section>
        </PageTransition>
      </main>
      <Footer />
    </div>
  );
}
