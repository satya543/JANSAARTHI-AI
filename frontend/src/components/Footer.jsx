import { Link } from 'react-router-dom';
import { ArrowUpRight } from 'lucide-react';

export default function Footer() {
  return (
    <footer className="border-t border-[#B7C5A5] bg-[#293F30] text-[#F5F2E8]">
      <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="grid gap-12 lg:grid-cols-12">
          <div className="lg:col-span-5 space-y-4">
            <div className="flex items-center gap-2.5">
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-[#DCE3C8] text-xs font-bold text-[#293F30]">
                JS
              </span>
              <span className="font-heading text-2xl font-bold tracking-tight text-[#F5F2E8]">
                JANSAARTHI-AI
              </span>
            </div>
            <p className="max-w-sm text-sm leading-relaxed text-[#DCE3C8]/85">
              An AI-powered Indian citizen document and welfare scheme assistant built for clarity,
              multilingual access, and verified public-service navigation.
            </p>
            <p className="font-editorial italic text-base text-[#B7C5A5]">
              “Less confusion. More confidence for every citizen.”
            </p>
          </div>

          <div className="grid grid-cols-2 gap-8 sm:grid-cols-3 lg:col-span-7">
            <div className="space-y-3">
              <h3 className="font-heading text-sm font-bold uppercase tracking-widest text-[#B7C5A5]">
                Platform
              </h3>
              <ul className="space-y-2 text-xs text-[#F5F2E8]/85">
                <li><Link to="/" className="hover:text-[#DCE3C8]">Home</Link></li>
                <li><Link to="/schemes" className="hover:text-[#DCE3C8]">Explore Schemes</Link></li>
                <li><Link to="/how-it-works" className="hover:text-[#DCE3C8]">How It Works</Link></li>
                <li><Link to="/assistant" className="hover:text-[#DCE3C8]">AI Assistant</Link></li>
                <li><Link to="/eligibility" className="hover:text-[#DCE3C8]">Eligibility Check</Link></li>
              </ul>
            </div>

            <div className="space-y-3">
              <h3 className="font-heading text-sm font-bold uppercase tracking-widest text-[#B7C5A5]">
                Organization
              </h3>
              <ul className="space-y-2 text-xs text-[#F5F2E8]/85">
                <li><Link to="/about" className="hover:text-[#DCE3C8]">About Us</Link></li>
                <li><Link to="/resources" className="hover:text-[#DCE3C8]">Resources &amp; FAQ</Link></li>
                <li><Link to="/contact" className="hover:text-[#DCE3C8]">Contact</Link></li>
                <li><Link to="/login" className="hover:text-[#DCE3C8]">Citizen Sign In</Link></li>
                <li><Link to="/register" className="hover:text-[#DCE3C8]">Create Account</Link></li>
              </ul>
            </div>

            <div className="space-y-3 col-span-2 sm:col-span-1">
              <h3 className="font-heading text-sm font-bold uppercase tracking-widest text-[#B7C5A5]">
                Official Portals
              </h3>
              <ul className="space-y-2 text-xs text-[#F5F2E8]/85">
                <li>
                  <a
                    href="https://www.myscheme.gov.in/"
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 hover:text-[#DCE3C8]"
                  >
                    myScheme.gov.in <ArrowUpRight className="h-3 w-3" />
                  </a>
                </li>
                <li>
                  <a
                    href="https://www.india.gov.in/"
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 hover:text-[#DCE3C8]"
                  >
                    India.gov.in <ArrowUpRight className="h-3 w-3" />
                  </a>
                </li>
                <li>
                  <a
                    href="https://www.digilocker.gov.in/"
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 hover:text-[#DCE3C8]"
                  >
                    DigiLocker <ArrowUpRight className="h-3 w-3" />
                  </a>
                </li>
              </ul>
            </div>
          </div>
        </div>

        <div className="mt-12 flex flex-col gap-3 border-t border-[#405B43] pt-6 text-[11px] text-[#DCE3C8]/75 sm:flex-row sm:items-center sm:justify-between">
          <p>
            © {new Date().getFullYear()} JANSAARTHI-AI. Citizen Guidance Platform. Always verify
            final submissions on official <span className="font-mono text-[#F5F2E8]">.gov.in</span> portals.
          </p>
          <div className="flex gap-5">
            <Link to="/resources" className="hover:text-[#F5F2E8]">Privacy Policy</Link>
            <Link to="/resources" className="hover:text-[#F5F2E8]">Public Disclaimer</Link>
          </div>
        </div>
      </div>
    </footer>
  );
}
