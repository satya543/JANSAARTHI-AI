import { createElement, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowDownRight, ArrowRight, BadgeCheck, BookOpenCheck, ChevronDown,
  FileCheck2, FileLock2, GitCompareArrows, Languages, Search, ShieldCheck,
  Sparkles, Waypoints,
} from 'lucide-react';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';

const HERO_COPY = {
  en: { first: 'Find your next step.', second: 'Know what comes with it.', description: 'Government support can be hard to navigate. Search schemes, understand the paperwork, and prepare a draft in one thoughtful workspace.' },
  hi: { first: 'अगला कदम खोजें।', second: 'उसकी तैयारी समझें।', description: 'सरकारी सहायता की जानकारी पाना कठिन हो सकता है। योजनाएँ खोजें, ज़रूरी कागज़ात समझें और आवेदन का मसौदा तैयार करें।' },
  te: { first: 'తదుపరి అడుగు కనుగొనండి.', second: 'కావాల్సిన వివరాలు తెలుసుకోండి.', description: 'ప్రభుత్వ సహాయాన్ని అర్థం చేసుకోవడం కష్టంగా ఉండవచ్చు. పథకాలను వెతకండి, పత్రాలను తెలుసుకోండి, దరఖాస్తు ముసాయిదాను సిద్ధం చేయండి.' },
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

function CivicOrbit() {
  return (
    <svg className="civic-orbit absolute inset-0 h-full w-full" viewBox="0 0 640 480" fill="none" aria-hidden="true">
      <path d="M51 330 169 246 270 294 363 160 566 96M116 430l136-88 106 36 108-88 124 22M221 68l48 100 94-8 78 90 111 10" stroke="currentColor" strokeWidth="1.5" strokeDasharray="4 9" />
      {[['51','330'],['169','246'],['270','294'],['363','160'],['566','96'],['116','430'],['252','342'],['358','378'],['466','290'],['590','312'],['221','68'],['269','168'],['363','160'],['441','250'],['552','260']].map(([cx, cy], index) => (
        <g key={`${cx}-${cy}-${index}`}>
          <circle cx={cx} cy={cy} r={index % 4 === 0 ? 8 : 4} fill={index % 4 === 0 ? '#D17842' : '#5277B3'} />
          <circle cx={cx} cy={cy} r={index % 4 === 0 ? 14 : 9} stroke="currentColor" strokeOpacity=".32" />
        </g>
      ))}
      <path d="M490 350h88m-44-44v88" stroke="currentColor" strokeOpacity=".28" />
      <circle cx="534" cy="350" r="28" stroke="currentColor" strokeOpacity=".32" />
    </svg>
  );
}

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
    <div className="min-h-screen bg-[#F4F0E8] text-[#17243A]">
      <Navbar />
      <main className="overflow-hidden">
        <section className="relative border-b border-[#DFD7C9] bg-[#F4F0E8]">
          <div className="mx-auto grid max-w-7xl items-center gap-9 px-5 pb-16 pt-12 sm:px-8 sm:pt-16 lg:min-h-[650px] lg:grid-cols-[1.04fr_.96fr] lg:gap-12 lg:px-10 lg:py-20">
            <div className="relative z-10 max-w-2xl">
              <div className="inline-flex items-center gap-2 rounded-full border border-[#D8CEBD] bg-white/75 px-3.5 py-1.5 text-[11px] font-bold uppercase tracking-[.15em] text-[#526684]">
                <span className="h-2 w-2 rounded-full bg-[#D17842]" /> Civic help, made clearer
              </div>
              <h1 className="mt-6 max-w-[12ch] font-display text-[2.8rem] font-semibold leading-[1.02] tracking-[-.045em] text-[#17243A] sm:text-6xl lg:text-[4.25rem]">
                {heroCopy.first} <span className="text-[#315995]">{heroCopy.second}</span>
              </h1>
              <p className="mt-5 max-w-xl text-base leading-7 text-[#586579] sm:text-lg">
                {heroCopy.description}
              </p>
              <div className="mt-8 flex flex-wrap items-center gap-3">
                <Link to={isAuthenticated ? '/dashboard' : '/register'} className="inline-flex items-center gap-2 rounded-full bg-[#203A66] px-6 py-3.5 text-sm font-semibold text-white shadow-lg shadow-[#203A66]/15 transition hover:-translate-y-0.5 hover:bg-[#315995]">
                  {isAuthenticated ? 'Open your workspace' : 'Create your workspace'} <ArrowRight className="h-4 w-4" />
                </Link>
                <Link to="/schemes" className="inline-flex items-center gap-2 rounded-full border border-[#CFC6B8] bg-white/60 px-6 py-3.5 text-sm font-semibold text-[#263956] transition hover:border-[#203A66] hover:bg-white">
                  Explore schemes <ArrowDownRight className="h-4 w-4" />
                </Link>
              </div>
              <div className="mt-9 flex flex-wrap gap-x-6 gap-y-2 border-t border-[#D9D1C3] pt-5 text-xs font-medium text-[#6B7481]">
                <span className="inline-flex items-center gap-1.5"><BadgeCheck className="h-4 w-4 text-[#315995]" /> Review every detail</span>
                <span className="inline-flex items-center gap-1.5"><Languages className="h-4 w-4 text-[#315995]" /> English · हिन्दी · తెలుగు</span>
              </div>
            </div>

            <div className="relative min-h-[390px] overflow-hidden rounded-[2rem] bg-[#203A66] p-5 text-white shadow-2xl shadow-[#203A66]/15 sm:min-h-[450px] sm:p-8 lg:min-h-[500px]">
              <CivicOrbit />
              <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_60%_42%,rgba(82,119,179,.28),transparent_54%)]" />
              <div className="relative z-10 flex h-full min-h-[350px] flex-col justify-between sm:min-h-[390px]">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <p className="text-[10px] font-bold uppercase tracking-[.2em] text-[#CAD7EF]">A calmer route through the details</p>
                    <p className="mt-2 font-display text-2xl sm:text-3xl">One question at a time.</p>
                  </div>
                  <span className="rounded-2xl border border-white/15 bg-white/10 p-3"><Sparkles className="h-5 w-5 text-[#F0BB7B]" /></span>
                </div>
                <div className="ml-auto w-full max-w-sm space-y-3">
                  <div className="rounded-2xl rounded-br-md border border-white/10 bg-[#172943]/90 p-4 shadow-xl backdrop-blur">
                    <p className="text-[10px] font-bold uppercase tracking-wider text-[#F0BB7B]">Your question</p>
                    <p className="mt-2 text-sm leading-6 text-white">What documents should I prepare before applying?</p>
                  </div>
                  <div className="rounded-2xl rounded-bl-md border border-[#B9CBE9]/20 bg-[#E6ECF5] p-4 text-[#17243A] shadow-xl">
                    <p className="text-[10px] font-bold uppercase tracking-wider text-[#315995]">A useful starting point</p>
                    <p className="mt-2 text-sm leading-6">Open a scheme to see its recorded documents and source. Requirements can differ by programme and state.</p>
                    <div className="mt-3 flex items-center gap-2 border-t border-[#CBD5E3] pt-3 text-[11px] font-semibold text-[#526684]"><FileCheck2 className="h-4 w-4" /> Confirm details on the official portal</div>
                  </div>
                </div>
                <div className="flex flex-wrap items-center gap-2 text-[10px] font-semibold uppercase tracking-wider text-[#C8D3E6]">
                  <span className="rounded-full border border-white/15 bg-white/10 px-3 py-1.5">Discover</span><ArrowRight className="h-3 w-3" />
                  <span className="rounded-full border border-white/15 bg-white/10 px-3 py-1.5">Understand</span><ArrowRight className="h-3 w-3" />
                  <span className="rounded-full border border-white/15 bg-white/10 px-3 py-1.5">Prepare</span>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section className="border-b border-[#DFD7C9] bg-white py-5">
          <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-5 sm:px-8 lg:px-10">
            <p className="max-w-xs text-xs leading-5 text-[#667184]">A practical toolkit for the moments between finding a programme and filling in its application.</p>
            <div className="flex flex-wrap gap-2 text-[11px] font-semibold text-[#33435D]">
              {['Scheme search', 'Eligibility guidance', 'Private document vault', 'Form preparation'].map((label) => <span key={label} className="rounded-full border border-[#E1DDD5] bg-[#F8F6F1] px-3.5 py-2">{label}</span>)}
            </div>
          </div>
        </section>

        <section className="bg-[#F4F0E8] py-16 sm:py-20">
          <div className="mx-auto max-w-7xl px-5 sm:px-8 lg:px-10">
            <div data-reveal className="reveal flex flex-col justify-between gap-4 md:flex-row md:items-end">
              <div><p className="text-[11px] font-bold uppercase tracking-[.18em] text-[#D17842]">From question to next step</p><h2 className="mt-3 max-w-xl font-display text-3xl leading-tight text-[#17243A] sm:text-4xl">A clear path through a complicated process.</h2></div>
              <p className="max-w-sm text-sm leading-6 text-[#687385]">Keep the moving parts together, and take each decision at your own pace.</p>
            </div>
            <div className="mt-9 grid gap-4 lg:grid-cols-3">
              {JOURNEY.map(({ number, icon: Icon, title, text }, index) => <article data-reveal key={number} style={{ transitionDelay: `${index * 90}ms` }} className="reveal group rounded-[1.6rem] border border-[#DED7CA] bg-white p-6 transition duration-300 hover:-translate-y-1 hover:border-[#B8C7DE] hover:shadow-xl hover:shadow-[#203A66]/[.06] sm:p-7">
                <div className="flex items-center justify-between"><span className="font-mono text-xs font-bold tracking-widest text-[#D17842]">{number}</span><span className="rounded-xl bg-[#E8EDF5] p-2.5 text-[#315995] transition group-hover:bg-[#203A66] group-hover:text-white">{createElement(Icon, { className: 'h-5 w-5' })}</span></div>
                <h3 className="mt-8 font-display text-xl text-[#17243A]">{title}</h3><p className="mt-2 text-sm leading-6 text-[#687385]">{text}</p>
              </article>)}
            </div>
          </div>
        </section>

        <section className="bg-white py-16 sm:py-20">
          <div className="mx-auto grid max-w-7xl gap-9 px-5 sm:px-8 lg:grid-cols-[.85fr_1.15fr] lg:items-start lg:px-10">
            <div data-reveal className="reveal lg:sticky lg:top-28">
              <p className="text-[11px] font-bold uppercase tracking-[.18em] text-[#315995]">Made for real-life paperwork</p>
              <h2 className="mt-3 font-display text-3xl leading-tight text-[#17243A] sm:text-4xl">Useful tools, with your judgement in the loop.</h2>
              <p className="mt-4 max-w-md text-sm leading-6 text-[#687385]">Public programmes use different rules and forms. JANSAARTHI-AI helps organize the information while keeping official sources and your own review in view.</p>
              <Link to="/how-it-works" className="mt-6 inline-flex items-center gap-2 text-sm font-bold text-[#315995] hover:text-[#D17842]">See how it works <ArrowRight className="h-4 w-4" /></Link>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              {TOOLS.map(({ icon: Icon, label, text }, index) => <article data-reveal key={label} style={{ transitionDelay: `${index * 60}ms` }} className="reveal rounded-[1.4rem] border border-[#E1DDD5] bg-[#F8F6F1] p-5 transition hover:border-[#C4D1E4] hover:bg-white">
                <span className="inline-flex rounded-xl bg-white p-2.5 text-[#315995] shadow-sm">{createElement(Icon, { className: 'h-5 w-5' })}</span><h3 className="mt-5 text-sm font-bold text-[#17243A]">{label}</h3><p className="mt-2 text-xs leading-5 text-[#6B7481]">{text}</p>
              </article>)}
            </div>
          </div>
        </section>

        <section className="bg-[#E9EDF4] py-16 sm:py-20">
          <div className="mx-auto max-w-4xl px-5 sm:px-8">
            <div className="mb-8 text-center"><p className="text-[11px] font-bold uppercase tracking-[.18em] text-[#315995]">Straight answers</p><h2 className="mt-3 font-display text-3xl text-[#17243A]">A few things you might be wondering.</h2></div>
            <div className="space-y-3">{FAQS.map((item, index) => { const open = openFaq === index; return <div key={item.q} className="overflow-hidden rounded-2xl border border-[#D5DCE7] bg-white">
              <button type="button" onClick={() => setOpenFaq(open ? -1 : index)} aria-expanded={open} className="flex w-full items-center justify-between gap-5 px-5 py-4 text-left text-sm font-semibold text-[#17243A] hover:bg-[#FBFAF7]"><span>{item.q}</span><ChevronDown className={`h-4 w-4 shrink-0 text-[#315995] transition-transform ${open ? 'rotate-180' : ''}`} /></button>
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
