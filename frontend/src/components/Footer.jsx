import { Link } from 'react-router-dom';
import { ArrowUpRight, ShieldCheck } from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';

export default function Footer() {
  const { t } = useLanguage();

  return (
    <footer className="border-t border-white/10 bg-[#070B0E] text-[#F1F5F9]">
      <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="grid gap-12 lg:grid-cols-12">
          <div className="lg:col-span-5 space-y-5">
            <div className="flex items-center gap-3">
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-[#10B981] to-[#059669] text-xs font-bold text-[#070B0E]">
                JS
              </span>
              <div>
                <span className="font-display block text-2xl font-bold tracking-tight text-[#F1F5F9]">
                  {t.brand}
                </span>
                <span className="text-[10px] font-semibold uppercase tracking-[0.18em] text-[#10B981]">
                  {t.tagline}
                </span>
              </div>
            </div>
            <p className="max-w-sm text-sm leading-relaxed text-[#94A3B8]">{t.footer.desc}</p>
            <p className="font-editorial italic text-xl text-[#F59E0B]">{t.footer.quote}</p>
            <div className="inline-flex items-center gap-2 rounded-full border border-[#10B981]/30 bg-[#121B20] px-3.5 py-1.5 text-[11px] font-medium text-[#10B981]">
              <ShieldCheck className="h-3.5 w-3.5" />
              {t.footer.piiBadge}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-8 sm:grid-cols-3 lg:col-span-7">
            <div className="space-y-3.5">
              <h3 className="font-heading text-xs font-bold uppercase tracking-[0.2em] text-[#10B981]">
                {t.footer.platform}
              </h3>
              <ul className="space-y-2.5 text-xs text-[#94A3B8]">
                <li><Link to="/" className="hover:text-[#F1F5F9] transition-colors">{t.publicNav.home}</Link></li>
                <li><Link to="/schemes" className="hover:text-[#F1F5F9] transition-colors">{t.publicNav.schemes}</Link></li>
                <li><Link to="/how-it-works" className="hover:text-[#F1F5F9] transition-colors">{t.publicNav.howItWorks}</Link></li>
                <li><Link to="/ai-assistant" className="hover:text-[#F1F5F9] transition-colors">{t.publicNav.assistant}</Link></li>
                <li><Link to="/eligibility" className="hover:text-[#F1F5F9] transition-colors">{t.nav.eligibility}</Link></li>
                <li><Link to="/compare" className="hover:text-[#F1F5F9] transition-colors">{t.nav.compare}</Link></li>
              </ul>
            </div>

            <div className="space-y-3.5">
              <h3 className="font-heading text-xs font-bold uppercase tracking-[0.2em] text-[#10B981]">
                {t.footer.organization}
              </h3>
              <ul className="space-y-2.5 text-xs text-[#94A3B8]">
                <li><Link to="/about" className="hover:text-[#F1F5F9] transition-colors">{t.publicNav.about}</Link></li>
                <li><Link to="/resources" className="hover:text-[#F1F5F9] transition-colors">{t.publicNav.resources}</Link></li>
                <li><Link to="/contact" className="hover:text-[#F1F5F9] transition-colors">{t.publicNav.contact}</Link></li>
                <li><Link to="/login" className="hover:text-[#F1F5F9] transition-colors">{t.nav.login}</Link></li>
                <li><Link to="/register" className="hover:text-[#F1F5F9] transition-colors">{t.nav.register}</Link></li>
                <li><Link to="/forgot-password" className="hover:text-[#F1F5F9] transition-colors">{t.auth.forgotPassword}</Link></li>
              </ul>
            </div>

            <div className="space-y-3.5 col-span-2 sm:col-span-1">
              <h3 className="font-heading text-xs font-bold uppercase tracking-[0.2em] text-[#10B981]">
                {t.footer.portals}
              </h3>
              <ul className="space-y-2.5 text-xs text-[#94A3B8]">
                <li>
                  <a href="https://www.myscheme.gov.in/" target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 hover:text-[#10B981]">
                    myScheme.gov.in <ArrowUpRight className="h-3 w-3" />
                  </a>
                </li>
                <li>
                  <a href="https://www.india.gov.in/" target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 hover:text-[#10B981]">
                    India.gov.in <ArrowUpRight className="h-3 w-3" />
                  </a>
                </li>
                <li>
                  <a href="https://www.digilocker.gov.in/" target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 hover:text-[#10B981]">
                    DigiLocker <ArrowUpRight className="h-3 w-3" />
                  </a>
                </li>
              </ul>
            </div>
          </div>
        </div>

        <div className="mt-14 flex flex-col gap-3 border-t border-white/10 pt-6 text-[11px] text-[#94A3B8] sm:flex-row sm:items-center sm:justify-between">
          <p>© {new Date().getFullYear()} {t.brand}. {t.footer.disclaimer}</p>
          <div className="flex gap-5">
            <Link to="/resources" className="hover:text-[#F1F5F9]">Privacy &amp; Data Protection</Link>
            <Link to="/resources" className="hover:text-[#F1F5F9]">Public Disclaimer</Link>
          </div>
        </div>
      </div>
    </footer>
  );
}
