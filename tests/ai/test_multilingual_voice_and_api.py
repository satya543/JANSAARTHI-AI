"""Tests for EN/HI/TE multilingual RAG, Voice Assistant, AI FastAPI router, and optional live marker."""

from __future__ import annotations

import os

import pytest
from jansaarthi_ai.multilingual import detect_language, expand_query_to_english
from jansaarthi_ai.schemas import LanguageCode, RAGQueryRequest, VoiceQueryRequest


def test_language_detection_and_cross_lingual_query_expansion():
    assert detect_language("What is the income limit for scholarship?") == LanguageCode.EN
    assert detect_language("छात्रवृत्ति की वार्षिक आय सीमा क्या है?") == LanguageCode.HI
    assert detect_language("ఉపకారవేతనం వార్షిక ఆదాయం పరిమితి ఎంత?") == LanguageCode.TE

    hi_expanded = expand_query_to_english("छात्रवृत्ति की वार्षिक आय सीमा क्या है?", LanguageCode.HI)
    assert "scholarship" in hi_expanded
    assert "income" in hi_expanded

    te_expanded = expand_query_to_english("ఉపకారవేతనం వార్షిక ఆదాయం పరిమితి ఎంత?", LanguageCode.TE)
    assert "scholarship" in te_expanded
    assert "income" in te_expanded


def test_telugu_and_hindi_queries_retrieve_english_scheme_records(ai_service):
    ai_service.index_reference_schemes()

    hi_resp = ai_service.ask(RAGQueryRequest(query="छात्रवृत्ति की वार्षिक आय सीमा क्या है?"))
    assert hi_resp.detected_query_language == LanguageCode.HI
    assert hi_resp.has_sufficient_evidence is True
    assert any("nsp-post-matric-scholarship" == c.source_document_id for c in hi_resp.citations)

    te_resp = ai_service.ask(RAGQueryRequest(query="రైతు వార్షిక ఆదాయం పథకం"))
    assert te_resp.detected_query_language == LanguageCode.TE
    assert te_resp.has_sufficient_evidence is True
    assert any("pm-kisan" == c.source_document_id for c in te_resp.citations)


def test_voice_assistant_supports_te_hi_en_non_blocking(ai_service):
    ai_service.index_reference_schemes()
    voice_res = ai_service.ask_voice(
        VoiceQueryRequest(transcript="ఉపకారవేతనం వార్షిక ఆదాయం పరిమితి ఎంత?")
    )
    assert voice_res.detected_language == LanguageCode.TE
    assert voice_res.speech_locale == "te-IN"
    assert voice_res.blocking_core_chat is False
    assert voice_res.browser_speech_config["lang"] == "te-IN"
    assert "#" not in voice_res.spoken_text


def test_ai_router_end_to_end(ai_client, ai_service, ap_student_profile, student_supporting_docs):
    ai_service.index_reference_schemes()

    health = ai_client.get("/api/ai/health")
    assert health.status_code == 200
    assert health.json()["config"]["embedding_dim"] == 768

    chat = ai_client.post(
        "/api/ai/chat",
        json={"query": "Post-Matric Scholarship income limit", "explanation_mode": "step_by_step"},
    )
    assert chat.status_code == 200
    assert chat.json()["has_sufficient_evidence"] is True

    sim = ai_client.post(
        "/api/ai/eligibility/simulate",
        json={
            "scheme_id": "nsp-post-matric-scholarship",
            "profile": ap_student_profile.model_dump(mode="json"),
            "documents": [d.model_dump(mode="json") for d in student_supporting_docs],
        },
    )
    assert sim.status_code == 200
    assert sim.json()["llm_decided_eligibility"] is False

    copilot = ai_client.post(
        "/api/ai/copilot/form-draft",
        json={
            "scheme_id": "nsp-post-matric-scholarship",
            "profile": ap_student_profile.model_dump(mode="json"),
            "documents": [d.model_dump(mode="json") for d in student_supporting_docs],
        },
    )
    assert copilot.status_code == 200
    assert copilot.json()["auto_submitted"] is False

    cmp_resp = ai_client.post(
        "/api/ai/schemes/compare",
        json={"scheme_ids": ["pm-kisan", "nsp-post-matric-scholarship"]},
    )
    assert cmp_resp.status_code == 200

    metrics = ai_client.get("/metrics")
    assert metrics.status_code == 200
    assert "jansaarthi_ai_processing_duration_seconds" in metrics.text


@pytest.mark.skipif(
    not (os.getenv("GEMINI_EMBED_API_KEY") and os.getenv("SUPABASE_URL")),
    reason="Live integration test requires GEMINI_EMBED_API_KEY and SUPABASE_URL.",
)
def test_live_gemini_embedding_dimension_integration():
    """Optional live smoke test separated from mocked CI unit tests."""
    from jansaarthi_ai.embeddings import GeminiEmbeddingService

    svc = GeminiEmbeddingService()
    res = svc.embed_query("PM-KISAN eligibility criteria")
    assert res.dimensions == 768
    assert res.is_offline_fallback is False
