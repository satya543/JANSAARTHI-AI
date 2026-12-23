import { useState } from 'react';
import Navbar from './Navbar';
import Sidebar from './Sidebar';
import { PageTransition } from './animations/MotionPrimitives';

export default function AppLayout({ children }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  return (
    <div className="min-h-screen flex flex-col bg-[#E8EDDC]/55">
      <Navbar showSidebarToggle onToggleSidebar={() => setSidebarOpen(true)} />
      <div className="flex flex-1">
        <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
        <main className="flex-1 min-w-0 p-4 sm:p-6 lg:p-10">
          <PageTransition className="mx-auto max-w-6xl">{children}</PageTransition>
        </main>
      </div>
    </div>
  );
}
