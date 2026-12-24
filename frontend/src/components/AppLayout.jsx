import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Bot, FileUp, Sparkles } from 'lucide-react';
import Navbar from './Navbar';
import Sidebar from './Sidebar';
import { useAuth } from '../context/AuthContext';
import { PageTransition } from './animations/MotionPrimitives';

export default function AppLayout({ children }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { user } = useAuth();

  return (
    <div className="min-h-screen flex flex-col bg-[#E8EDDC]/60">
      <Navbar showSidebarToggle onToggleSidebar={() => setSidebarOpen(true)} />
      <div className="flex flex-1">
        <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
        <div className="flex-1 min-w-0 flex flex-col">
          {/* Workspace Quick-Action Bar */}
          <div className="border-b border-[#B7C5A5]/60 bg-[#F5F2E8]/80 px-4 py-2.5 sm:px-6 lg:px-10">
            <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2 text-xs text-[#30352F]/80">
                <span className="inline-flex h-2 w-2 rounded-full bg-[#405B43]" />
                <span className="font-semibold text-[#293F30]">{user?.fullName || 'Citizen'}</span>
                <span className="hidden sm:inline">•</span>
                <span className="hidden sm:inline">{user?.state || 'India'}</span>
              </div>
              <div className="flex items-center gap-2">
                <Link
                  to="/documents/upload"
                  className="inline-flex items-center gap-1.5 rounded-full border border-[#B7C5A5] bg-[#E8EDDC] px-3 py-1 text-[11px] font-semibold text-[#293F30] hover:bg-[#DCE3C8] transition-colors"
                >
                  <FileUp className="h-3 w-3 text-[#405B43]" /> Upload Doc
                </Link>
                <Link
                  to="/assistant"
                  className="inline-flex items-center gap-1.5 rounded-full bg-[#405B43] px-3 py-1 text-[11px] font-semibold text-[#F5F2E8] hover:bg-[#293F30] transition-colors"
                >
                  <Bot className="h-3 w-3" /> Ask AI Copilot
                </Link>
                <Link
                  to="/eligibility"
                  className="hidden sm:inline-flex items-center gap-1.5 rounded-full border border-[#405B43]/40 bg-[#F5F2E8] px-3 py-1 text-[11px] font-semibold text-[#293F30] hover:bg-[#DCE3C8] transition-colors"
                >
                  <Sparkles className="h-3 w-3 text-[#405B43]" /> Check Eligibility
                </Link>
              </div>
            </div>
          </div>

          <main className="flex-1 p-4 sm:p-6 lg:p-10">
            <PageTransition className="mx-auto max-w-6xl">{children}</PageTransition>
          </main>
        </div>
      </div>
    </div>
  );
}
