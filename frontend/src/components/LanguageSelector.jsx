import { Globe } from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';
import { LANGUAGES } from '../data/translations';

export default function LanguageSelector({ compact = false }) {
  const { language, changeLanguage } = useLanguage();

  return (
    <div className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 shadow-xs">
      <Globe className="h-4 w-4 text-teal-600 shrink-0" aria-hidden="true" />
      <label htmlFor="language-select" className="sr-only">
        Select Language
      </label>
      <select
        id="language-select"
        aria-label="Select Language"
        value={language}
        onChange={(e) => changeLanguage(e.target.value)}
        className="bg-transparent text-xs font-semibold text-slate-700 focus:outline-none cursor-pointer"
      >
        {LANGUAGES.map((lang) => (
          <option key={lang.code} value={lang.code}>
            {compact ? lang.code.toUpperCase() : `${lang.native} (${lang.label})`}
          </option>
        ))}
      </select>
    </div>
  );
}
