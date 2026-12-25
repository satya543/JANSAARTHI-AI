"""Non-blocking multilingual Voice Assistant (Phase 12) for EN, HI, and TE.

Supports:
- Voice input (pre-transcribed text or audio bytes via configurable STT provider)
- Language detection (English, Hindi, Telugu)
- Grounded RAG query orchestration
- Spoken response sanitization + configurable TTS or browser Web Speech API descriptor
"""

from __future__ import annotations

import base64
import re
from collections.abc import Callable

from jansaarthi_ai.config import AIConfig, get_ai_config
from jansaarthi_ai.multilingual import SPEECH_LOCALES, detect_language
from jansaarthi_ai.rag import RAGPipeline
from jansaarthi_ai.schemas import (
    RAGQueryRequest,
    VoiceQueryRequest,
    VoiceQueryResponse,
)

_MARKDOWN_CLEAN_RE = re.compile(r"[#*`_>\[\]]+")


def sanitize_for_speech(text: str, max_chars: int = 900) -> str:
    """Strip markdown syntax so browser/server TTS speaks natural prose."""
    cleaned = _MARKDOWN_CLEAN_RE.sub("", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:max_chars]


class VoiceAssistant:
    """Optional voice interaction layer sitting cleanly on top of RAGPipeline."""

    def __init__(
        self,
        rag_pipeline: RAGPipeline,
        config: AIConfig | None = None,
        stt_provider: Callable[[bytes, str], str] | None = None,
        tts_provider: Callable[[str, str], bytes] | None = None,
    ) -> None:
        self.rag = rag_pipeline
        self.config = config or get_ai_config()
        self._stt_provider = stt_provider
        self._tts_provider = tts_provider

    def handle_voice_query(self, request: VoiceQueryRequest) -> VoiceQueryResponse:
        """Process a voice query in EN, HI, or TE without ever blocking core text chat."""
        transcript = (request.transcript or "").strip()

        if not transcript and request.audio_base64:
            if self._stt_provider is None:
                raise ValueError(
                    "Audio transcription requires either a client transcript (e.g. browser Web Speech API) "
                    "or a configured server-side STT provider."
                )
            audio_bytes = base64.b64decode(request.audio_base64)
            lang_hint = (request.preferred_language.value if request.preferred_language else "en-IN")
            transcript = self._stt_provider(audio_bytes, lang_hint).strip()

        if not transcript:
            raise ValueError("Either 'transcript' or 'audio_base64' must produce non-empty text.")

        detected = request.preferred_language or detect_language(transcript)
        locale = SPEECH_LOCALES[detected]

        rag_response = self.rag.answer_question(
            RAGQueryRequest(
                query=transcript,
                language=detected,
                document_id=request.document_id,
                scheme_id=request.scheme_id,
                explanation_mode=request.explanation_mode,
            )
        )

        spoken_text = sanitize_for_speech(rag_response.answer)
        audio_out_b64: str | None = None
        if self._tts_provider is not None:
            audio_out_bytes = self._tts_provider(spoken_text, locale)
            audio_out_b64 = base64.b64encode(audio_out_bytes).decode("ascii")

        return VoiceQueryResponse(
            transcript=transcript,
            detected_language=detected,
            answer_text=rag_response.answer,
            spoken_text=spoken_text,
            speech_locale=locale,
            voice_provider=self.config.voice_provider,
            browser_speech_config={
                "stt_api": "SpeechRecognition",
                "tts_api": "speechSynthesis",
                "lang": locale,
                "supported_locales": list(SPEECH_LOCALES.values()),
            },
            rag_response=rag_response,
            audio_base64=audio_out_b64,
            blocking_core_chat=False,
        )
