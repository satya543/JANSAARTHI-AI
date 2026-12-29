"""Shared synthetic fixtures for JANSAARTHI-AI intelligence layer tests."""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from prometheus_client import CollectorRegistry

REPO_ROOT = Path(__file__).resolve().parents[2]
AI_ENGINE_DIR = REPO_ROOT / "ai-engine"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(AI_ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(AI_ENGINE_DIR))

from jansaarthi_ai.app import create_ai_app
from jansaarthi_ai.config import AIConfig
from jansaarthi_ai.embeddings import JinaEmbeddingService
from jansaarthi_ai.ingestion import DocumentIngestionPipeline
from jansaarthi_ai.llm import LLMRouter
from jansaarthi_ai.service import JanSaarthiAIService
from jansaarthi_ai.vector_store import InMemoryPgVectorMirror

from backend.eligibility.models import (
    AddressInfo,
    BankDetails,
    SupportingDocument,
    UserProfile,
)
from backend.monitoring.metrics import create_metrics

FIXED_REF_DATE = date(2026, 12, 24)


class FakeJinaEmbedClient:
    """Mock httpx client verifying `jina-embeddings-v3`, `dimensions=1024`, and `task` mapping."""

    def __init__(self, fail_times: int = 0) -> None:
        self.calls: list[dict] = []
        self._remaining_failures = fail_times

    def post(self, url: str, headers: dict, json: dict) -> SimpleNamespace:
        self.calls.append({"url": url, "headers": dict(headers), "json": dict(json)})
        if self._remaining_failures > 0:
            self._remaining_failures -= 1
            raise RuntimeError("transient 429 rate limit")
        dim = int(json["dimensions"])
        texts = json["input"]
        data = []
        for idx, text in enumerate(texts):
            vec = [0.0] * dim
            base = float((len(text) + idx) % 11 + 1)
            vec[0] = base / 10.0
            vec[1] = 0.5
            vec[idx % dim] = max(vec[idx % dim], 0.25)
            data.append({"index": idx, "embedding": vec})
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {"data": data, "usage": {"total_tokens": len(texts) * 5}},
        )


class FakeGeminiChatClient:
    def __init__(self, reply: str = "Grounded Gemini answer.") -> None:
        self.reply = reply
        self.calls: list[dict] = []
        self.models = self

    def generate_content(self, model: str, contents: str, config: dict) -> SimpleNamespace:
        self.calls.append({"model": model, "contents": contents, "config": config})
        return SimpleNamespace(text=self.reply)


class FakeGroqClient:
    def __init__(self, reply: str = "Grounded Groq answer.") -> None:
        self.reply = reply
        self.calls: list[dict] = []
        self.chat = self
        self.completions = self

    def create(
        self,
        model: str,
        messages: list[dict],
        temperature: float,
        max_tokens: int | None = None,
    ) -> SimpleNamespace:
        self.calls.append({"model": model, "messages": messages, "temperature": temperature})
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=self.reply))])


@pytest.fixture
def ai_config() -> AIConfig:
    return AIConfig(
        allow_offline_fallback=True,
        embedding_requests_per_second=0.0,  # Avoid sleeping in unit tests
    )


@pytest.fixture
def ai_service(ai_config: AIConfig) -> JanSaarthiAIService:
    store = InMemoryPgVectorMirror(expected_dim=1024)
    emb = JinaEmbeddingService(config=ai_config)
    llm = LLMRouter(config=ai_config)
    ingestion = DocumentIngestionPipeline(
        config=ai_config,
        ocr_callable=lambda _bytes, _lang: (
            "Government of Andhra Pradesh\n"
            "Notification No. GO-2026-44\n"
            "Annual family income limit: Rs. 2,50,000\n"
            "Age between 18 and 35 years\n"
            "Required documents: Aadhaar Card, Income Certificate, Bonafide Certificate\n"
            "Last date to apply: 2026-10-31"
        ),
    )
    metrics = create_metrics(registry=CollectorRegistry())
    return JanSaarthiAIService(
        config=ai_config,
        embedding_service=emb,
        vector_store=store,
        llm_router=llm,
        ingestion=ingestion,
        metrics=metrics,
    )


@pytest.fixture
def ai_client(ai_service: JanSaarthiAIService) -> TestClient:
    app = create_ai_app(service=ai_service, metrics=ai_service.metrics)
    return TestClient(app)


@pytest.fixture
def ap_student_profile() -> UserProfile:
    """Synthetic simulator scenario: Age 19, Income ₹1,50,000, Undergraduate, Andhra Pradesh."""
    return UserProfile(
        user_id="synth-student-ap-19",
        full_name="Kavya Reddy",
        date_of_birth=date(2007, 6, 15),
        annual_family_income_inr=150000,
        state="Andhra Pradesh",
        district="Visakhapatnam",
        occupation="student",
        education_level="undergraduate",
        currently_enrolled=True,
        social_category="obc",
        mobile_number="9876543210",
        email="kavya.synth@example.in",
        aadhaar_last4="6789",
        address=AddressInfo(
            line1="45 Beach Road",
            district="Visakhapatnam",
            state="Andhra Pradesh",
            pin_code="530002",
        ),
        bank_details=BankDetails(
            account_holder_name="Kavya Reddy",
            account_number_last4="1122",
            ifsc_code="SBIN0004321",
        ),
    )


@pytest.fixture
def student_supporting_docs() -> list[SupportingDocument]:
    return [
        SupportingDocument(
            document_id="doc-id-ap",
            document_type="aadhaar_card",
            issue_date=date(2022, 1, 1),
            verified_by_user=True,
            extraction_confidence=0.96,
            extracted_fields={
                "full_name": "Kavya Reddy",
                "date_of_birth": "2007-06-15",
                "state": "Andhra Pradesh",
                "district": "Visakhapatnam",
                "pin_code": "530002",
            },
        ),
        SupportingDocument(
            document_id="doc-inc-ap",
            document_type="income_certificate",
            issue_date=date(2026, 7, 1),
            expiry_date=date(2027, 6, 30),
            verified_by_user=True,
            extraction_confidence=0.93,
            extracted_fields={"annual_family_income_inr": 150000},
        ),
    ]
