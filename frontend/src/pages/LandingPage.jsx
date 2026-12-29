import { createElement, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowDownRight, ArrowRight, BadgeCheck, BookOpenCheck, ChevronDown,
  FileCheck2, FileLock2, GitCompareArrows, Languages, Search, ShieldCheck,
  Waypoints,
} from 'lucide-react';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import schemesHero from '../assets/government-schemes-hero.webp';

const HERO_COPY = {
  en: { first: 'Government schemes,', second: 'made easier.', description: 'Find Central and State support, understand eligibility, and make sense of the paperwork—all in one clear place.' },
  hi: { first: 'सरकारी योजनाएँ,', second: 'अब आसान।', description: 'केंद्र और राज्य की सहायता योजनाएँ खोजें, पात्रता समझें और आवेदन के कागज़ात एक ही जगह व्यवस्थित करें।' },
  te: { first: 'ప్రభుత్వ పథకాలు,', second: 'ఇప్పుడు సులభం.', description: 'కేంద్ర, రాష్ట్ర పథకాలను కనుగొనండి, అర్హతను అర్థం చేసుకోండి, దరఖాస్తు పత్రాలను ఒకే చోట సిద్ధం చేసుకోండి.' },
};

const FAQS = [
  {
    q: 'Does JANSAARTHI-AI submit an application for me?',
    a: 'No. It helps you understand schemes, prepare a checklist, and review a form draft. You stay in control and submit through the official government portal.',
  },
  {
    q: 'Can I use my documents to prepare a form?',
    a: 'You can upload documents to your private vault. Extracted details are suggestions for you to verify. Sensitive values remain subject to your review before they are used in a draft.',
  },
  {
    q: 'Which languages can I use?',
    a: 'The platform supports English, Hindi, and Telugu for its interface and AI assistance.',
  },
  {
    q: 'Where do scheme details come from?',
    a: 'Scheme records are drawn from the project catalogue and show source information where available. Confirm current rules, deadlines, and submissions on the official portal.',
  },
];

const JOURNEY = [
  { number: '01', icon: Search, title: 'Start with your goal', text: 'Search a scheme or tell the assistant what you are trying to do. Compare options side by side.' },
  { number: '02', icon: FileLock2, title: 'Gather the right papers', text: 'Keep certificates in your private document vault and review the details the system can read.' },
  { number: '03', icon: FileCheck2, title: 'Prepare with confidence', text: 'Check the eligibility notes and build a form draft you can review before visiting an official portal.' },
];

const TOOLS = [
  { icon: Waypoints, label: 'Scheme discovery', text: 'Browse and compare Central and State programme records.' },
  { icon: Languages, label: 'Three languages', text: 'Get help in English, Hindi, or Telugu.' },
  { icon: BookOpenCheck, label: 'Plain-language guidance', text: 'Understand requirements and what a form field is asking.' },
  { icon: ShieldCheck, label: 'Your review comes first', text: 'Check extracted details and every draft before using it.' },
];

export default function LandingPage() {
  const { isAuthenticated } = useAuth();
  const { language } = useLanguage();
  const heroCopy = HERO_COPY[language] || HERO_COPY.en;
  const [openFaq, setOpenFaq] = useState(0);

  useEffect(() => {
    const nodes = document.querySelectorAll('[data-reveal]');
    if (!('IntersectionObserver' in window)) {
      nodes.forEach((node) => node.classList.add('is-visible'));
      return undefined;
    }
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12 });
    nodes.forEach((node) => observer.observe(node));
    return () => observer.disconnect();
  }, []);

  return (
    <div className="min-h-screen bg-[#F4F8FF] text-[#17243A]">
      <Navbar />
      <main className="overflow-hidden">
        <section className="relative overflow-hidden bg-[#14233D] text-[#FFF9EF]">
          <div className="mx-auto grid max-w-7xl items-center lg:min-h-[650px] lg:grid-cols-[.94fr_1.06fr]">
            <div className="relative z-10 px-5 py-14 sm:px-8 sm:py-20 lg:px-10 lg:py-24">
              <div className="inline-flex items-center gap-2 rounded-full border border-[#E6A354]/40 bg-[#E6A354]/10 px-3.5 py-1.5 text-[11px] font-bold uppercase tracking-[.15em] text-[#F2BE7D]">
                <span className="h-2 w-2 rounded-full bg-[#E8874B]" /> Central &amp; State schemes · scholarships · welfare
              </div>
              <h1 className="mt-7 max-w-[12ch] font-display text-[2.9rem] font-semibold leading-[1.02] tracking-[-.045em] sm:text-6xl lg:text-[4.4rem]">
                {heroCopy.first} <span className="text-[#F0B56C]">{heroCopy.second}</span>
              </h1>
              <p className="mt-5 max-w-xl text-base leading-7 text-[#D6DCE6] sm:text-lg">{heroCopy.description}</p>
              <div className="mt-8 flex flex-wrap items-center gap-3">
                <Link to={isAuthenticated ? '/dashboard' : '/register'} className="inline-flex items-center gap-2 rounded-full bg-[#E8874B] px-6 py-3.5 text-sm font-bold text-[#17243A] shadow-lg shadow-black/20 transition hover:-translate-y-0.5 hover:bg-[#F3B56D]">
                  {isAuthenticated ? 'Open your workspace' : 'Find a scheme'} <ArrowRight className="h-4 w-4" />
                </Link>
                <Link to="/eligibility" className="inline-flex items-center gap-2 rounded-full border border-white/25 bg-white/[.06] px-6 py-3.5 text-sm font-semibold text-white transition hover:border-[#F0B56C] hover:bg-white/10">
                  Check eligibility <ArrowDownRight className="h-4 w-4" />
                </Link>
              </div>
              <div className="mt-9 flex flex-wrap gap-x-6 gap-y-2 border-t border-white/15 pt-5 text-xs font-medium text-[#D6DCE6]">
                <span className="inline-flex items-center gap-1.5"><BadgeCheck className="h-4 w-4 text-[#F0B56C]" /> Review before you submit</span>
                <span className="inline-flex items-center gap-1.5"><Languages className="h-4 w-4 text-[#F0B56C]" /> English · हिन्दी · తెలుగు</span>
              </div>
            </div>
            <div className="hero-visual relative min-h-[390px] overflow-hidden sm:min-h-[500px] lg:min-h-[650px]">
              <img src={schemesHero} alt="Navy government application folder with an embossed map of India and blank scheme paperwork" className="hero-image absolute inset-0 h-full w-full object-cover object-center" />
              <div className="absolute inset-0 bg-gradient-to-r from-[#14233D] via-[#14233D]/10 to-transparent lg:from-[#14233D]/50 lg:via-transparent" />
              <div className="absolute bottom-6 left-5 right-5 flex flex-wrap items-end justify-between gap-3 sm:bottom-9 sm:left-8 sm:right-8">
                <div className="rounded-2xl border border-white/20 bg-[#14233D]/75 px-4 py-3 text-white shadow-xl backdrop-blur-md">
                  <p className="text-[10px] font-bold uppercase tracking-[.16em] text-[#F0B56C]">One guided journey</p>
                  <p className="mt-1 font-display text-lg">Discover · Understand · Prepare</p>
                </div>
                <span className="rounded-full bg-[#E8874B] px-3.5 py-2 text-[10px] font-bold uppercase tracking-[.14em] text-[#17243A]">Your next step, made clear</span>
              </div>
            </div>
          </div>
        </section>

        <section className="border-b border-[#DFE8F4] bg-white py-5">
          <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-5 sm:px-8 lg:px-10">
            <p className="max-w-xs text-xs leading-5 text-[#667184]">A practical toolkit for the moments between finding a programme and filling in its application.</p>
            <div className="flex flex-wrap gap-2 text-[11px] font-semibold text-[#33435D]">
              {['Scheme search', 'Eligibility guidance', 'Private document vault', 'Form preparation'].map((label) => <span key={label} className="rounded-full border border-[#E8EEF6] bg-[#F7FAFF] px-3.5 py-2">{label}</span>)}
            </div>
          </div>
        </section>

        <section className="bg-[#F4F8FF] py-16 sm:py-20">
          <div className="mx-auto max-w-7xl px-5 sm:px-8 lg:px-10">
            <div data-reveal className="reveal flex flex-col justify-between gap-4 md:flex-row md:items-end">
              <div><p className="text-[11px] font-bold uppercase tracking-[.18em] text-[#D17842]">From question to next step</p><h2 className="mt-3 max-w-xl font-display text-3xl leading-tight text-[#17243A] sm:text-4xl">A clear path through a complicated process.</h2></div>
              <p className="max-w-sm text-sm leading-6 text-[#687385]">Keep the moving parts together, and take each decision at your own pace.</p>
            </div>
            <div className="mt-9 grid gap-4 lg:grid-cols-3">
              {JOURNEY.map(({ number, icon: Icon, title, text }, index) => <article data-reveal key={number} style={{ transitionDelay: `${index * 90}ms` }} className="reveal group rounded-[1.6rem] border border-[#DFE8F4] bg-white p-6 transition duration-300 hover:-translate-y-1 hover:border-[#B8C7DE] hover:shadow-xl hover:shadow-[#203A66]/[.06] sm:p-7">
                <div className="flex items-center justify-between"><span className="font-mono text-xs font-bold tracking-widest text-[#D17842]">{number}</span><span className="rounded-xl bg-[#E8EDF5] p-2.5 text-[#315995] transition group-hover:bg-[#203A66] group-hover:text-white">{createElement(Icon, { className: 'h-5 w-5' })}</span></div>
                <h3 className="mt-8 font-display text-xl text-[#17243A]">{title}</h3><p className="mt-2 text-sm leading-6 text-[#687385]">{text}</p>
              </article>)}
            </div>
          </div>
        </section>

        <section className="bg-[#EEF4FC] py-16 sm:py-20">
          <div className="mx-auto grid max-w-7xl gap-9 px-5 sm:px-8 lg:grid-cols-[.85fr_1.15fr] lg:items-start lg:px-10">
            <div data-reveal className="reveal lg:sticky lg:top-28">
              <p className="text-[11px] font-bold uppercase tracking-[.18em] text-[#315995]">Made for real-life paperwork</p>
              <h2 className="mt-3 font-display text-3xl leading-tight text-[#17243A] sm:text-4xl">Useful tools, with your judgement in the loop.</h2>
              <p className="mt-4 max-w-md text-sm leading-6 text-[#687385]">Public programmes use different rules and forms. JANSAARTHI-AI helps organize the information while keeping official sources and your own review in view.</p>
              <Link to="/how-it-works" className="mt-6 inline-flex items-center gap-2 text-sm font-bold text-[#315995] hover:text-[#D17842]">See how it works <ArrowRight className="h-4 w-4" /></Link>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              {TOOLS.map(({ icon: Icon, label, text }, index) => <article data-reveal key={label} style={{ transitionDelay: `${index * 60}ms` }} className="reveal rounded-[1.4rem] border border-[#DFE8F4] bg-[#FBFDFF] p-5 transition hover:border-[#C96F42] hover:bg-white">
                <span className="inline-flex rounded-xl bg-white p-2.5 text-[#315995] shadow-sm">{createElement(Icon, { className: 'h-5 w-5' })}</span><h3 className="mt-5 text-sm font-bold text-[#17243A]">{label}</h3><p className="mt-2 text-xs leading-5 text-[#6B7481]">{text}</p>
              </article>)}
            </div>
          </div>
        </section>

        <section className="bg-[#E6E1E8] py-16 sm:py-20">
          <div className="mx-auto max-w-4xl px-5 sm:px-8">
            <div className="mb-8 text-center"><p className="text-[11px] font-bold uppercase tracking-[.18em] text-[#315995]">Straight answers</p><h2 className="mt-3 font-display text-3xl text-[#17243A]">A few things you might be wondering.</h2></div>
            <div className="space-y-3">{FAQS.map((item, index) => { const open = openFaq === index; return <div key={item.q} className="overflow-hidden rounded-2xl border border-[#D7D0DD] bg-[#F8FBFF]">
              <button type="button" onClick={() => setOpenFaq(open ? -1 : index)} aria-expanded={open} className="flex w-full items-center justify-between gap-5 px-5 py-4 text-left text-sm font-semibold text-[#17243A] hover:bg-[#FFFFFF]"><span>{item.q}</span><ChevronDown className={`h-4 w-4 shrink-0 text-[#315995] transition-transform ${open ? 'rotate-180' : ''}`} /></button>
              {open && <p className="border-t border-[#E4E7EC] px-5 py-4 text-sm leading-6 text-[#657184]">{item.a}</p>}
            </div>; })}</div>
          </div>
        </section>

        <section className="bg-[#203A66] px-5 py-14 text-white sm:px-8 sm:py-16">
          <div className="mx-auto flex max-w-7xl flex-col justify-between gap-7 sm:flex-row sm:items-center lg:px-2">
            <div><p className="text-[11px] font-bold uppercase tracking-[.18em] text-[#F0BB7B]">Your next step starts here</p><h2 className="mt-3 max-w-2xl font-display text-3xl leading-tight sm:text-4xl">Make the process feel a little more manageable.</h2><p className="mt-3 max-w-xl text-sm leading-6 text-[#D6DEEC]">Explore a scheme, prepare a document checklist, and keep your application notes in one place.</p></div>
            <Link to={isAuthenticated ? '/dashboard' : '/register'} className="inline-flex shrink-0 items-center justify-center gap-2 rounded-full bg-[#F0BB7B] px-6 py-3.5 text-sm font-bold text-[#17243A] transition hover:-translate-y-0.5 hover:bg-white">{isAuthenticated ? 'Go to your workspace' : 'Get started'} <ArrowRight className="h-4 w-4" /></Link>
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
