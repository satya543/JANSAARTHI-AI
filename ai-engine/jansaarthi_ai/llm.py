"""Configurable LLM provider layer: Gemini (primary) + Groq (optional) + offline extractive."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from jansaarthi_ai.config import AIConfig, get_ai_config


@dataclass(frozen=True)
class LLMResponse:
    text: str
    provider: str
    model: str
    is_offline_fallback: bool = False


class LLMRouter:
    """Route generation calls across Gemini (primary), Groq (optional), and offline fallback."""

    def __init__(
        self,
        config: AIConfig | None = None,
        gemini_client_override: Any | None = None,
        groq_client_override: Any | None = None,
    ) -> None:
        self.config = config or get_ai_config()
        self._gemini_client = gemini_client_override
        self._groq_client = groq_client_override

    def _get_gemini_client(self) -> Any:
        if self._gemini_client is not None:
            return self._gemini_client
        from google import genai  # type: ignore[import-untyped]

        self._gemini_client = genai.Client(api_key=self.config.gemini_chat_api_key)
        return self._gemini_client

    def _get_groq_client(self) -> Any:
        if self._groq_client is not None:
            return self._groq_client
        from groq import Groq  # type: ignore[import-untyped]

        self._groq_client = Groq(api_key=self.config.groq_api_key)
        return self._groq_client

    def _call_gemini(self, system_prompt: str, user_prompt: str, temperature: float) -> LLMResponse:
        client = self._get_gemini_client()
        response = client.models.generate_content(
            model=self.config.gemini_chat_model,
            contents=user_prompt,
            config={
                "system_instruction": system_prompt,
                "temperature": temperature,
            },
        )
        return LLMResponse(
            text=str(getattr(response, "text", "") or "").strip(),
            provider="gemini",
            model=self.config.gemini_chat_model,
        )

    def _call_groq(self, system_prompt: str, user_prompt: str, temperature: float) -> LLMResponse:
        client = self._get_groq_client()
        completion = client.chat.completions.create(
            model=self.config.groq_chat_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
        )
        content = completion.choices[0].message.content or ""
        return LLMResponse(
            text=content.strip(),
            provider="groq",
            model=self.config.groq_chat_model,
        )

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        preferred_provider: Literal["auto", "gemini", "groq"] = "auto",
        temperature: float = 0.1,
        offline_fallback_text: str | None = None,
    ) -> LLMResponse:
        """Generate grounded text via Gemini (primary), optional Groq, or safe offline fallback."""
        order: list[str]
        if preferred_provider == "groq":
            order = ["groq", "gemini"]
        elif preferred_provider == "gemini":
            order = ["gemini", "groq"]
        else:
            order = (
                ["groq", "gemini"]
                if self.config.primary_llm_provider == "groq"
                else ["gemini", "groq"]
            )

        errors: list[str] = []
        for provider in order:
            if provider == "gemini" and (self._gemini_client is not None or self.config.has_gemini_chat):
                try:
                    return self._call_gemini(system_prompt, user_prompt, temperature)
                except Exception as exc:  # noqa: BLE001
                    errors.append(f"gemini: {exc}")
            elif provider == "groq" and (self._groq_client is not None or self.config.has_groq):
                try:
                    return self._call_groq(system_prompt, user_prompt, temperature)
                except Exception as exc:  # noqa: BLE001
                    errors.append(f"groq: {exc}")

        if self.config.allow_offline_fallback and offline_fallback_text is not None:
            return LLMResponse(
                text=offline_fallback_text,
                provider="offline_extractive",
                model="deterministic_extractive",
                is_offline_fallback=True,
            )

        raise RuntimeError(
            f"No configured LLM provider succeeded. Errors: {'; '.join(errors) or 'no API keys configured'}."
        )
