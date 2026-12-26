import { Link } from 'react-router-dom';
import { ArrowUpRight, ShieldCheck } from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';

export default function Footer() {
  const { t } = useLanguage();

  return (
    <footer className="border-t border-[#173A32]/12 bg-[#173A32] text-[#F7F5ED]">
      <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="grid gap-12 lg:grid-cols-12">
          <div className="lg:col-span-5 space-y-5">
            <div className="flex items-center gap-3">
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#F7F5ED] text-xs font-bold text-[#173A32]">
                JS
              </span>
              <div>
                <span className="font-display block text-2xl font-bold tracking-tight text-[#F7F5ED]">
                  {t.brand}
                </span>
                <span className="text-[10px] font-semibold uppercase tracking-[0.18em] text-[#C7A96B]">
                  {t.tagline}
                </span>
              </div>
            </div>
            <p className="max-w-sm text-sm leading-relaxed text-[#DCE8D8]">{t.footer.desc}</p>
            <p className="font-editorial italic text-xl text-[#C7A96B]">{t.footer.quote}</p>
            <div className="inline-flex items-center gap-2 rounded-full border border-[#C7A96B]/40 bg-[#245B4A] px-3.5 py-1.5 text-[11px] font-medium text-[#F7F5ED]">
              <ShieldCheck className="h-3.5 w-3.5 text-[#C7A96B]" />
              {t.footer.piiBadge}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-8 sm:grid-cols-3 lg:col-span-7">
            <div className="space-y-3.5">
              <h3 className="font-heading text-xs font-bold uppercase tracking-[0.2em] text-[#C7A96B]">
                Navigation
              </h3>
              <ul className="space-y-2.5 text-xs text-[#DCE8D8]">
                <li><Link to="/" className="hover:text-white transition-colors">{t.publicNav.home}</Link></li>
                <li><Link to="/about" className="hover:text-white transition-colors">{t.publicNav.about}</Link></li>
                <li><Link to="/how-it-works" className="hover:text-white transition-colors">{t.publicNav.howItWorks}</Link></li>
                <li><Link to="/contact" className="hover:text-white transition-colors">{t.publicNav.contact}</Link></li>
              </ul>
            </div>

            <div className="space-y-3.5">
              <h3 className="font-heading text-xs font-bold uppercase tracking-[0.2em] text-[#C7A96B]">
                Citizen Access
              </h3>
              <ul className="space-y-2.5 text-xs text-[#DCE8D8]">
                <li><Link to="/login" className="hover:text-white transition-colors">{t.nav.login}</Link></li>
                <li><Link to="/register" className="hover:text-white transition-colors">{t.nav.register}</Link></li>
                <li><Link to="/forgot-password" className="hover:text-white transition-colors">{t.auth.forgotPassword}</Link></li>
                <li><Link to="/admin/login" className="hover:text-white transition-colors">Admin Portal</Link></li>
              </ul>
            </div>

            <div className="space-y-3.5 col-span-2 sm:col-span-1">
              <h3 className="font-heading text-xs font-bold uppercase tracking-[0.2em] text-[#C7A96B]">
                {t.footer.portals}
              </h3>
              <ul className="space-y-2.5 text-xs text-[#DCE8D8]">
                <li>
                  <a href="https://www.myscheme.gov.in/" target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 hover:text-[#C7A96B]">
                    myScheme.gov.in <ArrowUpRight className="h-3 w-3" />
                  </a>
                </li>
                <li>
                  <a href="https://www.india.gov.in/" target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 hover:text-[#C7A96B]">
                    India.gov.in <ArrowUpRight className="h-3 w-3" />
                  </a>
                </li>
                <li>
                  <a href="https://www.digilocker.gov.in/" target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 hover:text-[#C7A96B]">
                    DigiLocker <ArrowUpRight className="h-3 w-3" />
                  </a>
                </li>
              </ul>
            </div>
          </div>
        </div>

        <div className="mt-14 flex flex-col gap-3 border-t border-white/15 pt-6 text-[11px] text-[#DCE8D8] sm:flex-row sm:items-center sm:justify-between">
          <p>© {new Date().getFullYear()} {t.brand}. {t.footer.disclaimer}</p>
          <div className="flex gap-5">
            <Link to="/about" className="hover:text-white">Privacy &amp; Data Protection</Link>
            <Link to="/how-it-works" className="hover:text-white">Public Disclaimer</Link>
          </div>
        </div>
      </div>
    </footer>
  );
}
