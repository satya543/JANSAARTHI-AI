import { Link } from 'react-router-dom';
import { ArrowUpRight, ShieldCheck } from 'lucide-react';

export default function Footer() {
  return (
    <footer className="border-t border-[#405B43] bg-[#293F30] text-[#F5F2E8]">
      <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="grid gap-12 lg:grid-cols-12">
          <div className="lg:col-span-5 space-y-5">
            <div className="flex items-center gap-3">
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#DCE3C8] text-xs font-bold text-[#293F30]">
                JS
              </span>
              <div>
                <span className="font-display block text-2xl tracking-tight text-[#F5F2E8]">
                  JANSAARTHI-AI
                </span>
                <span className="text-[10px] font-semibold uppercase tracking-[0.18em] text-[#B7C5A5]">
                  Civic Intelligence Platform
                </span>
              </div>
            </div>
            <p className="max-w-sm text-sm leading-relaxed text-[#DCE3C8]/85">
              An AI-powered Indian citizen document and welfare scheme assistant built for clarity,
              multilingual access in English, Hindi &amp; Telugu, and verified public-service navigation.
            </p>
            <p className="font-editorial italic text-xl text-[#DCE3C8]">
              “Less confusion. More confidence for every citizen.”
            </p>
            <div className="inline-flex items-center gap-2 rounded-full border border-[#405B43] bg-[#405B43]/35 px-3.5 py-1.5 text-[11px] font-medium text-[#DCE3C8]">
              <ShieldCheck className="h-3.5 w-3.5 text-[#B7C5A5]" />
              PII-Protected Citizen Document Architecture
            </div>
          </div>

          <div className="grid grid-cols-2 gap-8 sm:grid-cols-3 lg:col-span-7">
            <div className="space-y-3.5">
              <h3 className="font-heading text-xs font-bold uppercase tracking-[0.2em] text-[#B7C5A5]">
                Platform
              </h3>
              <ul className="space-y-2.5 text-xs text-[#F5F2E8]/85">
                <li><Link to="/" className="hover:text-[#DCE3C8] transition-colors">Home</Link></li>
                <li><Link to="/schemes" className="hover:text-[#DCE3C8] transition-colors">Explore Schemes</Link></li>
                <li><Link to="/how-it-works" className="hover:text-[#DCE3C8] transition-colors">How It Works</Link></li>
                <li><Link to="/ai-assistant" className="hover:text-[#DCE3C8] transition-colors">AI Assistant</Link></li>
                <li><Link to="/eligibility" className="hover:text-[#DCE3C8] transition-colors">Eligibility Check</Link></li>
                <li><Link to="/compare" className="hover:text-[#DCE3C8] transition-colors">Compare Schemes</Link></li>
              </ul>
            </div>

            <div className="space-y-3.5">
              <h3 className="font-heading text-xs font-bold uppercase tracking-[0.2em] text-[#B7C5A5]">
                Organization
              </h3>
              <ul className="space-y-2.5 text-xs text-[#F5F2E8]/85">
                <li><Link to="/about" className="hover:text-[#DCE3C8] transition-colors">About Us</Link></li>
                <li><Link to="/resources" className="hover:text-[#DCE3C8] transition-colors">Resources &amp; FAQ</Link></li>
                <li><Link to="/contact" className="hover:text-[#DCE3C8] transition-colors">Contact</Link></li>
                <li><Link to="/login" className="hover:text-[#DCE3C8] transition-colors">Citizen Sign In</Link></li>
                <li><Link to="/register" className="hover:text-[#DCE3C8] transition-colors">Create Account</Link></li>
                <li><Link to="/forgot-password" className="hover:text-[#DCE3C8] transition-colors">Reset Password</Link></li>
              </ul>
            </div>

            <div className="space-y-3.5 col-span-2 sm:col-span-1">
              <h3 className="font-heading text-xs font-bold uppercase tracking-[0.2em] text-[#B7C5A5]">
                Official Portals
              </h3>
              <ul className="space-y-2.5 text-xs text-[#F5F2E8]/85">
                <li>
                  <a
                    href="https://www.myscheme.gov.in/"
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 hover:text-[#DCE3C8] transition-colors"
                  >
                    myScheme.gov.in <ArrowUpRight className="h-3 w-3" />
                  </a>
                </li>
                <li>
                  <a
                    href="https://www.india.gov.in/"
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 hover:text-[#DCE3C8] transition-colors"
                  >
                    India.gov.in <ArrowUpRight className="h-3 w-3" />
                  </a>
                </li>
                <li>
                  <a
                    href="https://www.digilocker.gov.in/"
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 hover:text-[#DCE3C8] transition-colors"
                  >
                    DigiLocker <ArrowUpRight className="h-3 w-3" />
                  </a>
                </li>
              </ul>
            </div>
          </div>
        </div>

        <div className="mt-14 flex flex-col gap-3 border-t border-[#405B43] pt-6 text-[11px] text-[#DCE3C8]/75 sm:flex-row sm:items-center sm:justify-between">
          <p>
            © {new Date().getFullYear()} JANSAARTHI-AI. Citizen Guidance Platform. Always verify
            final submissions on official <span className="font-mono text-[#F5F2E8]">.gov.in</span> portals.
          </p>
          <div className="flex gap-5">
            <Link to="/resources" className="hover:text-[#F5F2E8]">Privacy &amp; Data Protection</Link>
            <Link to="/resources" className="hover:text-[#F5F2E8]">Public Disclaimer</Link>
          </div>
        </div>
      </div>
    </footer>
  );
}
