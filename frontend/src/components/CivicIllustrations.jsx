import { motion } from 'framer-motion';

/**
 * Original civic vector illustrations for JANSAARTHI-AI V3.
 * Represents Indian citizens, students, farmers, document verification, and voice inclusion
 * without fabricated government seals or generic robot imagery.
 */

export function HeroCivicIllustration() {
  return (
    <motion.svg
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.7 }}
      viewBox="0 0 520 420"
      className="w-full h-auto max-w-lg mx-auto"
      role="img"
      aria-label="Illustration of Indian citizens accessing verified government schemes and documents"
    >
      <defs>
        <linearGradient id="forestCard" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#173A32" />
          <stop offset="100%" stopColor="#245B4A" />
        </linearGradient>
        <linearGradient id="goldAccent" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stopColor="#C7A96B" />
          <stop offset="100%" stopColor="#DFC48C" />
        </linearGradient>
      </defs>

      {/* Warm sage backdrop */}
      <circle cx="260" cy="210" r="185" fill="#DCE8D8" opacity="0.65" />
      <circle cx="340" cy="120" r="85" fill="#EAE8DF" />

      {/* Main Document Dossier Card */}
      <rect x="85" y="72" width="290" height="260" rx="22" fill="#FFFFFF" stroke="#173A32" strokeOpacity="0.16" strokeWidth="2" />
      <rect x="85" y="72" width="290" height="54" rx="22" fill="url(#forestCard)" />
      <rect x="85" y="104" width="290" height="22" fill="url(#forestCard)" />

      {/* Card header dots */}
      <circle cx="116" cy="99" r="6" fill="#C7A96B" />
      <rect x="134" y="93" width="120" height="12" rx="6" fill="#F7F5ED" opacity="0.9" />

      {/* Verified Document Rows */}
      <rect x="112" y="150" width="236" height="44" rx="10" fill="#F7F5ED" stroke="#DCE8D8" strokeWidth="1.5" />
      <circle cx="136" cy="172" r="11" fill="#3A8B6F" />
      <path d="M131 172l3.5 3.5 6.5-7" stroke="#FFFFFF" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      <rect x="158" y="162" width="118" height="8" rx="4" fill="#173A32" />
      <rect x="158" y="176" width="84" height="6" rx="3" fill="#52605B" opacity="0.6" />

      <rect x="112" y="206" width="236" height="44" rx="10" fill="#F7F5ED" stroke="#DCE8D8" strokeWidth="1.5" />
      <circle cx="136" cy="228" r="11" fill="#245B4A" />
      <path d="M131 228l3.5 3.5 6.5-7" stroke="#FFFFFF" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      <rect x="158" y="218" width="142" height="8" rx="4" fill="#173A32" />
      <rect x="158" y="232" width="96" height="6" rx="3" fill="#52605B" opacity="0.6" />

      <rect x="112" y="262" width="236" height="44" rx="10" fill="#F7F5ED" stroke="#DCE8D8" strokeWidth="1.5" />
      <circle cx="136" cy="284" r="11" fill="#C7A96B" />
      <rect x="158" y="274" width="105" height="8" rx="4" fill="#173A32" />
      <rect x="158" y="288" width="130" height="6" rx="3" fill="#52605B" opacity="0.6" />

      {/* Floating Multilingual Badge */}
      <g transform="translate(290, 178)">
        <rect width="175" height="106" rx="18" fill="#173A32" stroke="#C7A96B" strokeWidth="1.5" />
        <text x="20" y="34" fill="#C7A96B" fontSize="11" fontWeight="700" letterSpacing="1.5">MULTILINGUAL</text>
        <text x="20" y="60" fill="#F7F5ED" fontSize="16" fontWeight="600">English • हिन्दी</text>
        <text x="20" y="84" fill="#DCE8D8" fontSize="16" fontWeight="600">తెలుగు Voice</text>
      </g>

      {/* Bottom Gold Accent Pill */}
      <rect x="122" y="348" width="216" height="36" rx="18" fill="url(#goldAccent)" />
      <text x="230" y="371" textAnchor="middle" fill="#173A32" fontSize="12" fontWeight="700">
        Verified Citations • Private Vault
      </text>
    </motion.svg>
  );
}

export function CitizenInclusionIllustration() {
  return (
    <svg
      viewBox="0 0 420 280"
      className="w-full h-auto"
      role="img"
      aria-label="Illustration of students, farmers, and households supported by JANSAARTHI-AI"
    >
      <rect x="16" y="20" width="388" height="240" rx="24" fill="#DCE8D8" opacity="0.45" />
      {/* Three Citizen Pillars: Farmer, Student, Household */}
      {[
        { x: 38, title: 'Farmers', subtitle: 'Land & Crop Support', color: '#173A32' },
        { x: 156, title: 'Students', subtitle: 'Scholarships', color: '#245B4A' },
        { x: 274, title: 'Families', subtitle: 'Housing & Health', color: '#3A8B6F' },
      ].map((card) => (
        <g key={card.title} transform={`translate(${card.x}, 48)`}>
          <rect width="108" height="184" rx="16" fill="#FFFFFF" stroke="#173A32" strokeOpacity="0.14" strokeWidth="1.5" />
          <circle cx="54" cy="48" r="22" fill={card.color} opacity="0.14" />
          <circle cx="54" cy="44" r="10" fill={card.color} />
          <path d="M36 70c4-10 32-10 36 0" fill={card.color} />
          <text x="54" y="106" textAnchor="middle" fill="#173A32" fontSize="13" fontWeight="700">{card.title}</text>
          <text x="54" y="124" textAnchor="middle" fill="#52605B" fontSize="10">{card.subtitle}</text>
          <rect x="20" y="144" width="68" height="8" rx="4" fill="#DCE8D8" />
          <rect x="26" y="158" width="56" height="8" rx="4" fill="#C7A96B" opacity="0.7" />
        </g>
      ))}
    </svg>
  );
}
