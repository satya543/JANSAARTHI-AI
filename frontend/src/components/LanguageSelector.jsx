import { Globe } from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';

export default function LanguageSelector({ compact = false }) {
  const { language, setLanguage } = useLanguage();

  return (
    <div
      className={`inline-flex items-center gap-1.5 rounded-full border border-[#173B32]/20 bg-white ${
        compact ? 'px-2.5 py-1 text-xs' : 'px-3 py-1.5 text-sm'
      } text-[#173B32] shadow-xs`}
    >
      <Globe className="h-3.5 w-3.5 text-[#245B4A] shrink-0" />
      <select
        aria-label="Select Language"
        value={language}
        onChange={(e) => setLanguage(e.target.value)}
        className="bg-transparent text-xs font-semibold text-[#173B32] focus:outline-none cursor-pointer"
      >
        <option className="bg-white text-[#173B32]" value="en">English</option>
        <option className="bg-white text-[#173B32]" value="hi">हिन्दी</option>
        <option className="bg-white text-[#173B32]" value="te">తెలుగు</option>
      </select>
    </div>
  );
}
