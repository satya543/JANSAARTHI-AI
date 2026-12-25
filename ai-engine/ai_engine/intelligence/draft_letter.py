"""Draft application letter generator for English, Hindi, and Telugu."""

from __future__ import annotations

from typing import List, Optional

from ai_engine.models.schemas import (
    DraftLetterRequest,
    DraftLetterResponse,
    LanguageCode,
    NotificationIntelligence,
)


def generate_draft_application_letter(
    request: DraftLetterRequest,
    intelligence: Optional[NotificationIntelligence] = None,
) -> DraftLetterResponse:
    """Generate a structured draft application letter grounded in scheme details."""
    missing: List[str] = []
    if "[" in request.applicantName:
        missing.append("applicantName")
    if "[" in request.applicantAddress:
        missing.append("applicantAddress")

    docs_list = (
        ", ".join(intelligence.required_documents)
        if intelligence and intelligence.required_documents
        else "Aadhaar Card, Income Certificate, Residence Proof"
    )
    notif_ref = (
        f" (Ref: {intelligence.title})" if intelligence and intelligence.title else ""
    )

    if request.language == LanguageCode.HI:
        subject = f"{request.schemeName} के अंतर्गत आवेदन पत्र{notif_ref}"
        body = (
            f"सेवा में,\nसंबंधित अधिकारी / विभाग,\n\n"
            f"विषय: {subject}\n\n"
            f"महोदय/महोदया,\n"
            f"मैं, {request.applicantName}, निवासी {request.applicantAddress}, "
            f"{request.schemeName} योजना के अंतर्गत लाभ प्राप्त करने हेतु आवेदन प्रस्तुत कर रहा/रही हूँ।\n\n"
            f"संलग्न दस्तावेज़: {docs_list}।\n\n"
            f"अतः आपसे निवेदन है कि मेरा आवेदन स्वीकार करने की कृपा करें।\n\n"
            f"भवदीय,\n{request.applicantName}"
        )
    elif request.language == LanguageCode.TE:
        subject = f"{request.schemeName} పథకం కింద దరఖాస్తు లేఖ{notif_ref}"
        body = (
            f"గౌరవనీయులైన అధికారి గారికి,\n\n"
            f"విషయం: {subject}\n\n"
            f"మహోదయా,\n"
            f"నేను {request.applicantName}, చిరునామా: {request.applicantAddress}, "
            f"{request.schemeName} పథకం కింద ప్రయోజనం పొందేందుకు దరఖాస్తు చేసుకుంటున్నాను.\n\n"
            f"జతచేసిన పత్రాలు: {docs_list}.\n\n"
            f"దయచేసి నా దరఖాస్తును పరిశీలించి ఆమోదించగలరు.\n\n"
            f"ఇట్లు,\n{request.applicantName}"
        )
    else:
        subject = f"Application for {request.schemeName}{notif_ref}"
        body = (
            f"To,\nThe Competent Authority / Nodal Officer,\n\n"
            f"Subject: {subject}\n\n"
            f"Respected Sir/Madam,\n"
            f"I, {request.applicantName}, residing at {request.applicantAddress}, "
            f"respectfully submit my application for benefits under the {request.schemeName} scheme.\n\n"
            f"Enclosed Supporting Documents: {docs_list}.\n\n"
            f"I request you to kindly verify my details and process my application.\n\n"
            f"Yours faithfully,\n{request.applicantName}"
        )

    return DraftLetterResponse(
        subject=subject,
        letter_body=body,
        language=request.language,
        missing_fields=missing,
        disclaimer=(
            "This is an AI-generated draft letter. Verify all personal details, "
            "attached documents, and official submission portal instructions before submitting."
        ),
    )
