import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Bot, FileUp, Sparkles } from 'lucide-react';
import Navbar from './Navbar';
import Sidebar from './Sidebar';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { PageTransition } from './animations/MotionPrimitives';

export default function AppLayout({ children }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { user } = useAuth();
  const { t } = useLanguage();

  return (
    <div className="min-h-screen flex flex-col bg-[#070B0E] text-[#F1F5F9]">
      <Navbar showSidebarToggle onToggleSidebar={() => setSidebarOpen(true)} />
      <div className="flex flex-1">
        <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
        <div className="flex-1 min-w-0 flex flex-col">
          <div className="border-b border-white/10 bg-[#0D1418]/90 px-4 py-2.5 sm:px-6 lg:px-10">
            <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2 text-xs text-[#94A3B8]">
                <span className="inline-flex h-2 w-2 rounded-full bg-[#10B981] shadow-[0_0_8px_#10B981]" />
                <span className="font-semibold text-[#F1F5F9]">{user?.fullName || 'Citizen'}</span>
                <span className="hidden sm:inline">•</span>
                <span className="hidden sm:inline">{user?.state || 'India'}</span>
              </div>
              <div className="flex items-center gap-2">
                <Link
                  to="/documents/upload"
                  className="inline-flex items-center gap-1.5 rounded-full border border-white/15 bg-[#121B20] px-3 py-1 text-[11px] font-semibold text-[#F1F5F9] hover:border-[#10B981]/50 transition-colors"
                >
                  <FileUp className="h-3 w-3 text-[#10B981]" /> {t.nav.upload}
                </Link>
                <Link
                  to="/assistant"
                  className="inline-flex items-center gap-1.5 rounded-full bg-[#10B981] px-3 py-1 text-[11px] font-bold text-[#070B0E] hover:bg-[#34D399] transition-colors"
                >
                  <Bot className="h-3 w-3" /> {t.nav.assistant}
                </Link>
                <Link
                  to="/eligibility"
                  className="hidden sm:inline-flex items-center gap-1.5 rounded-full border border-[#F59E0B]/40 bg-[#121B20] px-3 py-1 text-[11px] font-semibold text-[#F59E0B] hover:bg-[#F59E0B]/10 transition-colors"
                >
                  <Sparkles className="h-3 w-3" /> {t.nav.eligibility}
                </Link>
              </div>
            </div>
          </div>

          <main className="flex-1 p-4 sm:p-6 lg:p-10 bg-ambient-glow">
            <PageTransition className="mx-auto max-w-6xl">{children}</PageTransition>
          </main>
        </div>
      </div>
    </div>
  );
}
