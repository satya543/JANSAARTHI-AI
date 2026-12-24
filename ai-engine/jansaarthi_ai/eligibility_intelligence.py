"""Intelligent Eligibility Simulator reusing Laptop 4's deterministic rule engine.

CRITICAL SAFETY CONTRACT:
- Statutory eligibility decisions ALWAYS come from `backend.eligibility.EligibilityEngine`.
- The LLM is strictly limited to generating plain-language explanations of the
  already-computed deterministic result; it NEVER decides eligibility or guarantees approval.
"""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel

from backend.eligibility.models import (
    ApplicationReadinessResult,
    EligibilityAssessmentResult,
    SchemeDefinition,
    SupportingDocument,
    UserProfile,
)
from backend.eligibility.readiness import ApplicationReadinessEngine
from backend.eligibility.rule_engine import EligibilityEngine
from jansaarthi_ai.llm import LLMRouter
from jansaarthi_ai.multilingual import LANGUAGE_LABELS
from jansaarthi_ai.schemas import (
    ELIGIBILITY_EXPLANATION_DISCLAIMER,
    ExplanationMode,
    LanguageCode,
)


class EligibilitySimulationResponse(BaseModel):
    assessment: EligibilityAssessmentResult
    scheme_version: str
    explanation: str
    explanation_mode: ExplanationMode
    language: LanguageCode
    decided_by: str = "deterministic_rule_engine"
    llm_decided_eligibility: bool = False
    explanation_provider: str = "offline_extractive"
    readiness: ApplicationReadinessResult | None = None
    disclaimer: str = ELIGIBILITY_EXPLANATION_DISCLAIMER


class EligibilityIntelligence:
    """Wrap deterministic eligibility & readiness engines with grounded AI explanations."""

    def __init__(
        self,
        eligibility_engine: EligibilityEngine | None = None,
        readiness_engine: ApplicationReadinessEngine | None = None,
        llm_router: LLMRouter | None = None,
    ) -> None:
        self.eligibility_engine = eligibility_engine or EligibilityEngine()
        self.readiness_engine = readiness_engine or ApplicationReadinessEngine()
        self.llm = llm_router or LLMRouter()

    def simulate(
        self,
        profile: UserProfile,
        scheme: SchemeDefinition,
        documents: list[SupportingDocument] | None = None,
        language: LanguageCode = LanguageCode.EN,
        explanation_mode: ExplanationMode = ExplanationMode.SIMPLE,
        reference_date: date | None = None,
    ) -> EligibilitySimulationResponse:
        # 1. Deterministic published-rule evaluation (single source of truth).
        assessment = self.eligibility_engine.assess(
            profile=profile,
            scheme=scheme,
            reference_date=reference_date,
        )

        # 2. Optional transparent preparation readiness score (NOT approval probability).
        readiness = None
        if documents is not None:
            readiness = self.readiness_engine.calculate(
                scheme=scheme,
                profile=profile,
                documents=documents,
                reference_date=reference_date,
            )

        # 3. Deterministic baseline explanation text.
        lines = [
            f"Scheme: {scheme.name} (schema v{scheme.schema_version})",
            f"Deterministic Status: {assessment.status.value.upper()}",
            assessment.summary,
        ]
        if assessment.satisfied_conditions:
            lines.append(
                "Satisfied: " + "; ".join(c.label for c in assessment.satisfied_conditions)
            )
        if assessment.unsatisfied_conditions:
            lines.append(
                "Not satisfied: " + "; ".join(c.label for c in assessment.unsatisfied_conditions)
            )
        if assessment.missing_information:
            lines.append(
                "Missing info needed: " + "; ".join(m.label for m in assessment.missing_information)
            )
        if assessment.review_conditions:
            lines.append(
                "Needs manual review: " + "; ".join(r.label for r in assessment.review_conditions)
            )
        offline_text = "\n".join(lines)

        # 4. Optional LLM phrasing strictly constrained to explain the already-decided outcome.
        system_prompt = (
            "You explain a pre-computed deterministic government scheme eligibility result. "
            "You MUST NOT change the status, invent rules, or guarantee approval. "
            "Preserve exact rupee amounts, ages, and dates."
        )
        user_prompt = (
            f"Language: {LANGUAGE_LABELS[language]}\n"
            f"Explanation mode: {explanation_mode.value}\n"
            f"Pre-computed deterministic result (DO NOT ALTER STATUS):\n{offline_text}"
        )
        llm_res = self.llm.generate(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.1,
            offline_fallback_text=offline_text,
        )

        return EligibilitySimulationResponse(
            assessment=assessment,
            scheme_version=scheme.schema_version,
            explanation=llm_res.text,
            explanation_mode=explanation_mode,
            language=language,
            decided_by="deterministic_rule_engine",
            llm_decided_eligibility=False,
            explanation_provider=llm_res.provider,
            readiness=readiness,
            disclaimer=ELIGIBILITY_EXPLANATION_DISCLAIMER,
        )
