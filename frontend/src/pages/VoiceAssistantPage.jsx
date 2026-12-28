import { useEffect, useRef, useState } from 'react';
import { Mic, MicOff, Volume2, Square, Send, Languages, AlertCircle } from 'lucide-react';
import AppLayout from '../components/AppLayout';
import { aiService } from '../services/domainServices';
import { useLanguage } from '../context/LanguageContext';
import { formatForSpeech, selectPreferredVoice } from '../utils/speechFormatter';
import SafeMarkdown from '../components/SafeMarkdown';
import MessageCitations from '../components/MessageCitations';

const SPEECH_LOCALES = {
  en: 'en-IN',
  hi: 'hi-IN',
  te: 'te-IN',
};

const LANGUAGE_NAMES = {
  en: 'English',
  hi: 'हिन्दी (Hindi)',
  te: 'తెలుగు (Telugu)',
};

export default function VoiceAssistantPage() {
  const { language, setLanguage } = useLanguage();
  const [selectedLang, setSelectedLang] = useState(language || 'en');
  const [listening, setListening] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [loading, setLoading] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [speechSupported, setSpeechSupported] = useState(true);
  const [permissionError, setPermissionError] = useState('');
  const [speechLanguageNotice, setSpeechLanguageNotice] = useState('');
  const [history, setHistory] = useState([]);
  const [voices, setVoices] = useState([]);
  const recognitionRef = useRef(null);

  useEffect(() => {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      setSpeechSupported(false);
    }
    const loadVoices = () => {
      if (window.speechSynthesis?.getVoices) {
        setVoices(window.speechSynthesis.getVoices() || []);
      }
    };
    loadVoices();
    if (window.speechSynthesis && 'onvoiceschanged' in window.speechSynthesis) {
      window.speechSynthesis.onvoiceschanged = loadVoices;
    }
    return () => {
      recognitionRef.current?.stop?.();
      window.speechSynthesis?.cancel?.();
    };
  }, []);

  const handleLanguageChange = (lang) => {
    setSelectedLang(lang);
    setLanguage(lang);
    setSpeechLanguageNotice('');
  };

  const startListening = () => {
    setPermissionError('');
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      setSpeechSupported(false);
      return;
    }
    try {
      const rec = new SpeechRec();
      rec.lang = SPEECH_LOCALES[selectedLang] || 'en-IN';
      rec.interimResults = true;
      rec.continuous = false;
      rec.onresult = (event) => {
        const text = Array.from(event.results)
          .map((r) => r[0]?.transcript || '')
          .join(' ');
        setTranscript(text);
      };
      rec.onerror = (event) => {
        setListening(false);
        if (event.error === 'not-allowed') {
          setPermissionError('Microphone permission was denied. You can type your question below.');
        } else {
          setPermissionError(`Speech recognition issue (${event.error}). Text input is ready below.`);
        }
      };
      rec.onend = () => setListening(false);
      recognitionRef.current = rec;
      rec.start();
      setListening(true);
    } catch {
      setListening(false);
      setPermissionError('Unable to start microphone. Please use text input below.');
    }
  };

  const stopListening = () => {
    recognitionRef.current?.stop?.();
    setListening(false);
  };

  const speakResponse = (text, responseLanguage = selectedLang) => {
    const targetLanguage = ['en', 'hi', 'te'].includes(responseLanguage)
      ? responseLanguage
      : 'en';
    const cleanSpeech = formatForSpeech(text, targetLanguage);
    if (!window.speechSynthesis || !cleanSpeech) return;
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(cleanSpeech);
    utter.lang = SPEECH_LOCALES[targetLanguage] || 'en-IN';
    const available = voices.length ? voices : (window.speechSynthesis.getVoices?.() || []);
    const chosenVoice = selectPreferredVoice(available, targetLanguage);
    if (targetLanguage !== 'en' && !chosenVoice) {
      setSpeaking(false);
      setSpeechLanguageNotice(targetLanguage === 'te'
        ? 'ఈ పరికరంలో తెలుగు వాయిస్ అందుబాటులో లేదు. సమాధానం తెలుగులో చూపబడుతుంది; వినడానికి తెలుగు వాయిస్‌ను ప్రారంభించండి.'
        : 'इस डिवाइस पर हिंदी आवाज़ उपलब्ध नहीं है। उत्तर हिंदी में दिखेगा; सुनने के लिए हिंदी आवाज़ चालू करें।');
      return;
    }
    setSpeechLanguageNotice('');
    if (chosenVoice) {
      utter.voice = chosenVoice;
    }
    utter.rate = targetLanguage === 'te' ? 0.94 : 1.0;
    utter.onstart = () => setSpeaking(true);
    utter.onend = () => setSpeaking(false);
    utter.onerror = () => setSpeaking(false);
    window.speechSynthesis.speak(utter);
  };

  const stopSpeaking = () => {
    window.speechSynthesis?.cancel?.();
    setSpeaking(false);
  };

  const handleAsk = async (e) => {
    e?.preventDefault?.();
    const q = transcript.trim();
    if (!q) return;
    setLoading(true);
    try {
      const res = await aiService.sendMessage({
        message: q,
        language: selectedLang,
      });
      const answer = res.reply || res.answer || res.message || 'No grounded response returned.';
      const citations = res.citations || [];
      setHistory((prev) => [{ id: Date.now(), query: q, answer, language: selectedLang, citations }, ...prev]);
      speakResponse(answer, selectedLang);
      setTranscript('');
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppLayout>
      <div className="mx-auto max-w-4xl space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 rounded-3xl border border-[#10243A]/12 bg-white p-6">
          <div>
            <span className="text-xs font-bold uppercase tracking-[0.16em] text-[#245B9B]">
              Multilingual Voice Assistant
            </span>
            <h1 className="font-display text-3xl text-[#10243A]">Speak in English, Hindi, or Telugu</h1>
            <p className="mt-1 text-sm text-[#607184]">
              Ask about government schemes or documents. Responses stay in your selected language with citations.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Languages className="h-4 w-4 text-[#245B9B]" />
            <select
              aria-label="Voice assistant language"
              value={selectedLang}
              onChange={(e) => handleLanguageChange(e.target.value)}
              className="rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3 py-2 text-sm font-semibold text-[#10243A]"
            >
              {Object.entries(LANGUAGE_NAMES).map(([code, label]) => (
                <option key={code} value={code}>{label}</option>
              ))}
            </select>
          </div>
        </div>

        <div className="rounded-3xl border border-[#10243A]/12 bg-white p-6 space-y-5">
          <div className="flex flex-wrap items-center gap-3">
            {!listening ? (
              <button
                type="button"
                onClick={startListening}
                disabled={!speechSupported}
                className="inline-flex items-center gap-2 rounded-full bg-[#10243A] px-5 py-2.5 text-sm font-semibold text-[#F5F9FC] hover:bg-[#245B9B] disabled:opacity-50"
              >
                <Mic className="h-4 w-4" /> Start Recording ({LANGUAGE_NAMES[selectedLang]})
              </button>
            ) : (
              <button
                type="button"
                onClick={stopListening}
                className="inline-flex items-center gap-2 rounded-full bg-red-600 px-5 py-2.5 text-sm font-semibold text-white animate-pulse"
              >
                <MicOff className="h-4 w-4" /> Stop Recording
              </button>
            )}

            {speaking && (
              <button
                type="button"
                onClick={stopSpeaking}
                className="inline-flex items-center gap-2 rounded-full border border-[#10243A]/20 bg-[#E8F1FA] px-4 py-2 text-xs font-semibold text-[#10243A]"
              >
                <Square className="h-3.5 w-3.5" /> Stop Playback
              </button>
            )}
          </div>

          {(!speechSupported || permissionError || speechLanguageNotice) && (
            <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900">
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
              <span>
                {permissionError || speechLanguageNotice || 'Web Speech API is unavailable in this browser. Use the editable text fallback below.'}
              </span>
            </div>
          )}

          <form onSubmit={handleAsk} className="space-y-3">
            <label htmlFor="voice-transcript" className="block text-xs font-semibold uppercase tracking-wider text-[#607184]">
              Recognized / Editable Question ({LANGUAGE_NAMES[selectedLang]})
            </label>
            <textarea
              id="voice-transcript"
              rows={3}
              value={transcript}
              onChange={(e) => setTranscript(e.target.value)}
              placeholder="Speak or type your question about government schemes..."
              className="w-full rounded-2xl border border-[#10243A]/20 bg-[#F5F9FC] p-3.5 text-sm text-[#1E293B]"
            />
            <button
              type="submit"
              disabled={loading || !transcript.trim()}
              className="inline-flex items-center gap-2 rounded-full bg-[#245B9B] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#10243A] disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
              {loading ? 'Retrieving Grounded Answer…' : 'Ask JANSAARTHI-AI'}
            </button>
          </form>
        </div>

        <div className="space-y-4">
          {history.map((item) => (
          <div key={item.id} className="rounded-2xl border border-[#10243A]/12 bg-white p-5 space-y-2">
              <div className="flex items-center justify-between">
                <p className="text-xs font-bold uppercase text-[#245B9B]">
                  Query ({LANGUAGE_NAMES[item.language]})
                </p>
                <button
                  type="button"
                  onClick={() => speakResponse(item.answer, item.language)}
                  className="inline-flex items-center gap-1 rounded-full bg-[#A9DCC7] px-3 py-1 text-xs font-semibold text-[#10243A]"
                >
                  <Volume2 className="h-3.5 w-3.5" /> Play Audio
                </button>
              </div>
              <p className="font-semibold text-[#10243A]">{item.query}</p>
              <div className="text-sm leading-relaxed text-[#1E293B]"><SafeMarkdown content={item.answer} /></div>
              <MessageCitations citations={item.citations} />
              {item.citations?.length > 0 && (
                <div className="pt-2 border-t border-[#10243A]/10 text-xs text-[#607184]">
                  Sources: {item.citations.map((c) => c.title || c.source_document_id).join(' • ')}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </AppLayout>
  );
}
