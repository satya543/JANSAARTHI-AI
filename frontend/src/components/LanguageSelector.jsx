import { Globe } from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';
import { LANGUAGES } from '../data/translations';

export default function LanguageSelector({ compact = false }) {
  const { language, changeLanguage } = useLanguage();

  return (
    <div className="inline-flex items-center gap-1.5 rounded-full border border-[#B7C5A5] bg-[#F5F2E8] px-3 py-1.5 transition-colors hover:border-[#405B43]">
      <Globe className="h-3.5 w-3.5 text-[#405B43] shrink-0" aria-hidden="true" />
      <label htmlFor="language-select" className="sr-only">
        Select Language
      </label>
      <select
        id="language-select"
        aria-label="Select Language"
        value={language}
        onChange={(e) => changeLanguage(e.target.value)}
        className="bg-transparent text-xs font-semibold text-[#293F30] focus:outline-none cursor-pointer"
      >
        {LANGUAGES.map((lang) => (
          <option key={lang.code} value={lang.code} className="bg-[#F5F2E8] text-[#293F30]">
            {compact ? lang.code.toUpperCase() : `${lang.native} (${lang.label})`}
          </option>
        ))}
      </select>
    </div>
  );
}
