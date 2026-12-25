import { Globe } from 'lucide-react';
import { LANGUAGES } from '../data/translations';
import { useLanguage } from '../context/LanguageContext';

export default function LanguageSelector({ compact = false }) {
  const { language, setLanguage } = useLanguage();

  return (
    <div className="inline-flex items-center gap-1.5 rounded-full border border-white/15 bg-[#121B20] px-2.5 py-1 text-xs text-[#F1F5F9]">
      <Globe className="h-3.5 w-3.5 text-[#10B981] shrink-0" />
      <select
        aria-label="Select Language"
        value={language}
        onChange={(e) => setLanguage(e.target.value)}
        className="bg-transparent text-xs font-semibold text-[#F1F5F9] focus:outline-none cursor-pointer"
      >
        {LANGUAGES.map((lang) => (
          <option key={lang.code} value={lang.code} className="bg-[#0D1418] text-[#F1F5F9]">
            {compact ? lang.native : `${lang.native} (${lang.label})`}
          </option>
        ))}
      </select>
    </div>
  );
}
