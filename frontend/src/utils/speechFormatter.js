/**
 * Convert rich Markdown/RAG responses into clean, natural spoken text for TTS.
 * Language-aware normalization for English (en), Hindi (hi), and Telugu (te).
 */

const PORTAL_PHRASE = {
  en: 'the official government portal',
  hi: 'आधिकारिक सरकारी पोर्टल',
  te: 'అధికారిక ప్రభుత్వ పోర్టల్',
};

const RUPEE_WORD = {
  en: 'rupees',
  hi: 'रुपये',
  te: 'రూపాయలు',
};

export function formatForSpeech(rawText = '', language = 'en') {
  if (!rawText || typeof rawText !== 'string') return '';
  const lang = language === 'hi' || language === 'te' ? language : 'en';
  let text = rawText;

  // Remove code blocks and inline code backticks
  text = text.replace(/```[\s\S]*?```/g, ' ');
  text = text.replace(/`([^`]*)`/g, '$1');

  // Localize raw URLs so TTS never reads "h t t p s colon slash slash"
  text = text.replace(/https?:\/\/[^\s)]+/g, PORTAL_PHRASE[lang]);

  // Convert markdown links [label](url) -> label
  text = text.replace(/\[([^\]]+)\]\([^)]+\)/g, '$1');

  // Convert markdown headings into paused natural sentences
  text = text.replace(/^#{1,6}\s*(.+)$/gm, '$1.');

  // Strip bold/italic/strikethrough markers
  text = text.replace(/\*{1,3}([^*]+)\*{1,3}/g, '$1');
  text = text.replace(/_{1,3}([^_]+)_{1,3}/g, '$1');
  text = text.replace(/~~([^~]+)~~/g, '$1');
  text = text.replace(/\*/g, '');

  // Convert bullet list prefixes to natural pauses
  text = text.replace(/^\s*[-•*+]\s+/gm, ' ');

  // Remove leftover bracketed citation numbers like [1], [2] and source tags
  text = text.replace(/\[\d+\]/g, '');

  // Remove table pipes and divider lines
  text = text.replace(/^\s*\|?[\s:-]+\|[\s|:-]*$/gm, ' ');
  text = text.replace(/\|/g, ', ');

  // Normalize currency (₹6,000 / Rs. 6,000 / INR 6,000) into spoken language words
  text = text.replace(/(?:₹|Rs\.?|INR)\s*([\d,]+(?:\.\d+)?)/gi, (_, num) => {
    const cleanNum = num.replace(/,/g, '');
    return `${cleanNum} ${RUPEE_WORD[lang]}`;
  });

  // Expand common Indian government abbreviations for clearer pronunciation
  if (lang === 'te') {
    text = text
      .replace(/\bDBT\b/g, 'డి బి టి')
      .replace(/\be-?KYC\b/gi, 'ఇ కె వై సి')
      .replace(/\bOBC\b/g, 'ఓ బి సి')
      .replace(/\bEWS\b/g, 'ఇ డబ్ల్యూ ఎస్')
      .replace(/\bBPL\b/g, 'బి పి ఎల్')
      .replace(/\bPM-KISAN\b/gi, 'పి ఎం కిసాన్');
  } else if (lang === 'hi') {
    text = text
      .replace(/\bDBT\b/g, 'डी बी टी')
      .replace(/\be-?KYC\b/gi, 'ई केवाईसी')
      .replace(/\bPM-KISAN\b/gi, 'पीएम किसान');
  }

  // Collapse excess whitespace/newlines while preserving Telugu/Hindi sentence boundaries
  text = text.replace(/\n{2,}/g, '. ');
  text = text.replace(/\n/g, '. ');
  text = text.replace(/\s{2,}/g, ' ');
  text = text.replace(/\.\s*\./g, '.');

  return text.trim();
}

export function selectPreferredVoice(voices = [], language = 'en') {
  if (!Array.isArray(voices) || voices.length === 0) return null;
  const targetLocale = language === 'te' ? 'te-in' : language === 'hi' ? 'hi-in' : 'en-in';
  const shortCode = language === 'te' ? 'te' : language === 'hi' ? 'hi' : 'en';

  // Prefer natural/neural/Google/Microsoft voices matching the exact locale
  const exactMatches = voices.filter((v) => (v.lang || '').toLowerCase() === targetLocale);
  const langMatches = exactMatches.length
    ? exactMatches
    : voices.filter((v) => (v.lang || '').toLowerCase().startsWith(shortCode));

  if (!langMatches.length) return null;

  const preferredKeywords =
    language === 'te'
      ? ['shruti', 'mohan', 'google', 'natural', 'neural', 'telugu']
      : language === 'hi'
        ? ['swara', 'madhur', 'google', 'natural', 'hindi']
        : ['neerja', 'prabhat', 'google', 'natural', 'india'];

  for (const kw of preferredKeywords) {
    const match = langMatches.find((v) => (v.name || '').toLowerCase().includes(kw));
    if (match) return match;
  }
  return langMatches[0];
}
