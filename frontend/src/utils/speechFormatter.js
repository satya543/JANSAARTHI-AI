/**
 * Convert rich Markdown/RAG responses into clean, natural spoken text for TTS.
 * Ensures asterisks, markdown headings, raw URLs, and citation markers are never read aloud.
 */
export function formatForSpeech(rawText = '') {
  if (!rawText || typeof rawText !== 'string') return '';

  let text = rawText;

  // Remove code blocks and inline code backticks
  text = text.replace(/```[\s\S]*?```/g, ' ');
  text = text.replace(/`([^`]*)`/g, '$1');

  // Remove raw URLs so TTS never reads "h t t p s colon slash slash"
  text = text.replace(/https?:\/\/[^\s)]+/g, 'the official government portal');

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

  // Remove leftover bracketed citation numbers like [1], [2]
  text = text.replace(/\[\d+\]/g, '');

  // Remove table pipes and divider lines
  text = text.replace(/^\s*\|?[\s:-]+\|[\s|:-]*$/gm, ' ');
  text = text.replace(/\|/g, ', ');

  // Collapse excess whitespace/newlines
  text = text.replace(/\n{2,}/g, '. ');
  text = text.replace(/\n/g, '. ');
  text = text.replace(/\s{2,}/g, ' ');
  text = text.replace(/\.\s*\./g, '.');

  return text.trim();
}
