"""Intelligent Government Form-Filling Assistant endpoints."""

from __future__ import annotations

import hashlib
import json
import logging
import re
from typing import Annotated, Any
from uuid import NAMESPACE_URL, uuid5

import httpx
from app.core.deps import CurrentUser, DbDep, SettingsDep, StorageDep
from app.core.exceptions import (
    AIServiceError,
    BadRequestError,
    NotFoundError,
    PayloadTooLargeError,
    UnsupportedMediaTypeError,
)
from app.repositories.base import BaseRepository
from app.schemas.common import RequestModel
from app.services.gemini_document_service import DOCX_MIME, GeminiDocumentService
from app.utils.time import utcnow
from fastapi import APIRouter, File, Form, Response, UploadFile, status
from pydantic import Field

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/forms", tags=["Form Assistant"])

_FIELD_DEFINITIONS: list[dict[str, Any]] = [
    {
        "field_key": "full_name",
        "label": "Applicant Full Name",
        "field_type": "text",
        "required": True,
        "validation_rule": "Letters and spaces only, matching official ID",
        "hints": ["name", "applicant", "full_name", "beneficiary"],
        "vault_keys": ["full_name", "Name", "name", "applicant_name"],
        "supporting_document": "Aadhaar Card / PAN Card",
        "explanations": {
            "en": {
                "explanation": "Your legal full name as printed on Aadhaar or government ID.",
                "why_required": "Used to verify your identity and prevent duplicate benefit disbursements.",
                "what_to_enter": "Enter your full name without titles (Mr./Ms.) exactly as on Aadhaar.",
                "what_if_missing": "Application cannot be verified and will be rejected.",
            },
            "hi": {
                "explanation": "आधार या सरकारी पहचान पत्र के अनुसार आपका पूरा कानूनी नाम।",
                "why_required": "पहचान सत्यापन और दोहरे लाभ को रोकने के लिए आवश्यक।",
                "what_to_enter": "आधार के अनुसार बिना उपसर्ग के पूरा नाम लिखें।",
                "what_if_missing": "आवेदन सत्यापित नहीं हो सकेगा।",
            },
            "te": {
                "explanation": "ఆధార్ లేదా ప్రభుత్వ గుర్తింపు కార్డులో ఉన్న మీ పూర్తి పేరు.",
                "why_required": "గుర్తింపు నిర్ధారణ మరియు నకిలీ దరఖాస్తులను నివారించడానికి అవసరం.",
                "what_to_enter": "ఆధార్ కార్డులో ఉన్న విధంగా పూర్తి పేరు నమోదు చేయండి.",
                "what_if_missing": "దరఖాస్తు ధృవీకరణ పూర్తి కాదు.",
            },
        },
    },
    {
        "field_key": "father_or_spouse_name",
        "label": "Father / Spouse / Guardian Name",
        "field_type": "text",
        "required": True,
        "validation_rule": "Minimum 2 characters",
        "hints": ["father", "spouse", "guardian", "parent"],
        "vault_keys": ["father_or_spouse_name", "father_name", "Father Name", "Guardian Name"],
        "supporting_document": "Aadhaar Card / Ration Card",
        "explanations": {
            "en": {
                "explanation": "Full name of your father, mother, or spouse.",
                "why_required": "Distinguishes applicants with identical names and links family records.",
                "what_to_enter": "Enter the parent or spouse name printed on your Aadhaar or Ration Card.",
                "what_if_missing": "Verification officer may put the application on hold.",
            },
            "hi": {
                "explanation": "पिता, माता या जीवनसाथी का पूरा नाम।",
                "why_required": "समान नाम वाले आवेदकों की पहचान और परिवार रिकॉर्ड मिलान के लिए।",
                "what_to_enter": "आधार या राशन कार्ड के अनुसार नाम दर्ज करें।",
                "what_if_missing": "आवेदन लंबित रखा जा सकता है।",
            },
            "te": {
                "explanation": "తండ్రి, తల్లి లేదా జీవిత భాగస్వామి పూర్తి పేరు.",
                "why_required": "ఒకే పేరు ఉన్న దరఖాస్తుదారులను వేరు చేయడానికి అవసరం.",
                "what_to_enter": "ఆధార్ లేదా రేషన్ కార్డులో ఉన్న పేరు నమోదు చేయండి.",
                "what_if_missing": "దరఖాస్తు పరిశీలన ఆలస్యమవుతుంది.",
            },
        },
    },
    {
        "field_key": "date_of_birth",
        "label": "Date of Birth / Age",
        "field_type": "date",
        "required": True,
        "validation_rule": "DD/MM/YYYY format",
        "hints": ["dob", "birth", "age", "year of birth"],
        "vault_keys": ["date_of_birth", "dob", "Date of Birth", "age"],
        "supporting_document": "Aadhaar Card / Birth Certificate / Marksheet",
        "explanations": {
            "en": {
                "explanation": "Your official date of birth.",
                "why_required": "Determines age-based eligibility (student, youth, or senior citizen).",
                "what_to_enter": "Enter DD/MM/YYYY as printed on Aadhaar or 10th marksheet.",
                "what_if_missing": "Age eligibility cannot be confirmed.",
            },
            "hi": {
                "explanation": "आपकी आधिकारिक जन्म तिथि।",
                "why_required": "आयु-आधारित पात्रता की जांच के लिए।",
                "what_to_enter": "DD/MM/YYYY प्रारूप में जन्म तिथि दर्ज करें।",
                "what_if_missing": "आयु पात्रता सिद्ध नहीं होगी।",
            },
            "te": {
                "explanation": "మీ అధికారిక పుట్టిన తేదీ.",
                "why_required": "వయస్సు ఆధారిత అర్హతను నిర్ధారించడానికి.",
                "what_to_enter": "DD/MM/YYYY రూపంలో పుట్టిన తేదీ నమోదు చేయండి.",
                "what_if_missing": "వయస్సు అర్హత నిర్ధారించబడదు.",
            },
        },
    },
    {
        "field_key": "annual_income",
        "label": "Annual Family Income (INR)",
        "field_type": "currency",
        "required": True,
        "validation_rule": "Numeric INR amount matching Income Certificate",
        "hints": ["income", "annual_income", "rupees", "salary", "earning"],
        "vault_keys": ["annual_income", "Annual Income", "income"],
        "supporting_document": "Income Certificate issued by Tahsildar/MRO",
        "explanations": {
            "en": {
                "explanation": "Total annual household income from all sources.",
                "why_required": "Many welfare and scholarship schemes have an income ceiling.",
                "what_to_enter": "Enter the exact figure from your valid Income Certificate.",
                "what_if_missing": "Income-based scheme eligibility cannot be processed.",
            },
            "hi": {
                "explanation": "सभी स्रोतों से परिवार की कुल वार्षिक आय।",
                "why_required": "अधिकांश योजनाओं और छात्रवृत्तियों में आय सीमा लागू होती है।",
                "what_to_enter": "वैध आय प्रमाण पत्र में दर्ज सटीक राशि लिखें।",
                "what_if_missing": "आय-आधारित पात्रता अस्वीकार हो सकती है।",
            },
            "te": {
                "explanation": "కుటుంబ మొత్తం వార్షిక ఆదాయం.",
                "why_required": "చాలా సంక్షేమ పథకాలు మరియు స్కాలర్‌షిప్‌లకు ఆదాయ పరిమితి ఉంటుంది.",
                "what_to_enter": "ఆదాయ ధృవీకరణ పత్రంలో ఉన్న ఖచ్చితమైన మొత్తం నమోదు చేయండి.",
                "what_if_missing": "ఆదాయ అర్హత నిర్ధారణ జరగదు.",
            },
        },
    },
    {
        "field_key": "aadhaar_last4",
        "label": "Aadhaar Reference (Masked)",
        "field_type": "identifier",
        "required": True,
        "validation_rule": "12-digit Aadhaar (masked as XXXX-XXXX-1234 in drafts)",
        "hints": ["aadhaar", "uid", "aadhar"],
        "vault_keys": ["aadhaar_last4", "Aadhaar (Masked)", "aadhaar", "aadhaar_number", "Aadhaar Number"],
        "supporting_document": "Aadhaar Card",
        "explanations": {
            "en": {
                "explanation": "Your 12-digit Aadhaar identity reference.",
                "why_required": "Required for Direct Benefit Transfer (DBT) and e-KYC.",
                "what_to_enter": "Enter your Aadhaar number directly on the official portal (kept masked here).",
                "what_if_missing": "DBT disbursement and e-KYC may fail.",
            },
            "hi": {
                "explanation": "आपका 12 अंकों का आधार संदर्भ नंबर।",
                "why_required": "डीबीटी और ई-केवाईसी सत्यापन के लिए आवश्यक।",
                "what_to_enter": "आधिकारिक पोर्टल पर पूरा आधार दर्ज करें (यहाँ सुरक्षित रूप से छिपाया गया है)।",
                "what_if_missing": "डीबीटी भुगतान रुक सकता है।",
            },
            "te": {
                "explanation": "మీ 12 అంకెల ఆధార్ గుర్తింపు సంఖ్య.",
                "why_required": "డైరెక్ట్ బెనిఫిట్ ట్రాన్స్‌ఫర్ (DBT) మరియు e-KYC కోసం అవసరం.",
                "what_to_enter": "అధికారిక పోర్టల్‌లో పూర్తి ఆధార్ నమోదు చేయండి.",
                "what_if_missing": "DBT నగదు బదిలీ నిలిచిపోవచ్చు.",
            },
        },
    },
    {
        "field_key": "state",
        "label": "State / Union Territory",
        "field_type": "select",
        "required": True,
        "validation_rule": "Valid Indian State or UT",
        "hints": ["state", "domicile", "pradesh", "territory"],
        "vault_keys": ["state", "State"],
        "supporting_document": "Domicile / Residence Certificate / Aadhaar Card",
        "explanations": {
            "en": {
                "explanation": "Your state of permanent residence.",
                "why_required": "State-sponsored schemes are restricted to residents of that state.",
                "what_to_enter": "Select the state matching your domicile or Aadhaar address.",
                "what_if_missing": "State-level schemes cannot be matched.",
            },
            "hi": {
                "explanation": "आपके स्थायी निवास का राज्य।",
                "why_required": "राज्य योजनाएं केवल संबंधित राज्य के निवासियों के लिए होती हैं।",
                "what_to_enter": "निवास प्रमाण पत्र या आधार के अनुसार राज्य चुनें।",
                "what_if_missing": "राज्य-स्तरीय लाभ नहीं मिलेगा।",
            },
            "te": {
                "explanation": "మీ శాశ్వత నివాస రాష్ట్రం.",
                "why_required": "రాష్ట్ర పథకాలు ఆ రాష్ట్ర నివాసితులకు మాత్రమే వర్తిస్తాయి.",
                "what_to_enter": "నివాస ధృవీకరణ పత్రం ప్రకారం రాష్ట్రం ఎంచుకోండి.",
                "what_if_missing": "రాష్ట్ర పథకాల అర్హత నిర్ధారించబడదు.",
            },
        },
    },
    {
        "field_key": "district",
        "label": "District / Mandal",
        "field_type": "text",
        "required": True,
        "validation_rule": "Valid district name",
        "hints": ["district", "mandal", "taluk", "tehsil", "pin"],
        "vault_keys": ["district", "District"],
        "supporting_document": "Aadhaar Card / Income or Caste Certificate",
        "explanations": {
            "en": {
                "explanation": "Your residential district and local administrative block.",
                "why_required": "Routes your application to the local District/Mandal verification office.",
                "what_to_enter": "Enter your district name as printed on your certificate.",
                "what_if_missing": "Local office routing may fail.",
            },
            "hi": {
                "explanation": "आपका निवास जिला और तहसील/ब्लॉक।",
                "why_required": "आवेदन को स्थानीय सत्यापन कार्यालय तक भेजने के लिए।",
                "what_to_enter": "प्रमाण पत्र के अनुसार जिले का नाम दर्ज करें।",
                "what_if_missing": "सत्यापन प्रक्रिया में देरी होगी।",
            },
            "te": {
                "explanation": "మీ నివాస జిల్లా మరియు మండలం.",
                "why_required": "స్థానిక ధృవీకరణ కార్యాలయానికి దరఖాస్తును పంపడానికి అవసరం.",
                "what_to_enter": "ధృవీకరణ పత్రంలో ఉన్న జిల్లా పేరు నమోదు చేయండి.",
                "what_if_missing": "దరఖాస్తు పరిశీలన ఆలస్యమవుతుంది.",
            },
        },
    },
    {
        "field_key": "category",
        "label": "Social Category (General / OBC / SC / ST / EWS)",
        "field_type": "select",
        "required": False,
        "validation_rule": "Must match Caste/EWS certificate if claimed",
        "hints": ["category", "caste", "ews", "obc", "sc", "st"],
        "vault_keys": ["category", "Caste", "Social Category"],
        "supporting_document": "Caste Certificate / EWS Certificate",
        "explanations": {
            "en": {
                "explanation": "Your official social category for reservation or targeted benefits.",
                "why_required": "Determines eligibility for category-specific scholarships and fee waivers.",
                "what_to_enter": "Select General, OBC, SC, ST, or EWS as per your valid certificate.",
                "what_if_missing": "Application is evaluated under General category.",
            },
            "hi": {
                "explanation": "आरक्षण या लक्षित लाभ के लिए आपकी सामाजिक श्रेणी।",
                "why_required": "श्रेणी-आधारित छात्रवृत्ति और शुल्क छूट के लिए।",
                "what_to_enter": "वैध जाति/EWS प्रमाण पत्र के अनुसार श्रेणी चुनें।",
                "what_if_missing": "सामान्य श्रेणी के रूप में विचार किया जाएगा।",
            },
            "te": {
                "explanation": "ప్రత్యేక ప్రయోజనాల కోసం మీ సామాజిక వర్గం.",
                "why_required": "వర్గ ఆధారిత స్కాలర్‌షిప్‌లు మరియు ఫీజు రీయింబర్స్‌మెంట్ కోసం అవసరం.",
                "what_to_enter": "కుల లేదా EWS ధృవీకరణ పత్రం ప్రకారం ఎంచుకోండి.",
                "what_if_missing": "జనరల్ వర్గంగా పరిగణించబడుతుంది.",
            },
        },
    },
    {
        "field_key": "certificate_no",
        "label": "Supporting Certificate Reference Number",
        "field_type": "text",
        "required": False,
        "validation_rule": "Alphanumeric certificate number",
        "hints": ["certificate", "cert no", "reference", "registration no"],
        "vault_keys": ["certificate_no", "Certificate No"],
        "supporting_document": "Income / Caste / Domicile Certificate",
        "explanations": {
            "en": {
                "explanation": "The unique tracking number printed on your Income or Caste certificate.",
                "why_required": "Enables online verification against state e-District portals.",
                "what_to_enter": "Enter the exact alphanumeric certificate number.",
                "what_if_missing": "Manual document verification may be required.",
            },
            "hi": {
                "explanation": "आय या जाति प्रमाण पत्र पर अंकित अद्वितीय प्रमाण पत्र संख्या।",
                "why_required": "ई-डिस्ट्रिक्ट पोर्टल पर ऑनलाइन सत्यापन के लिए।",
                "what_to_enter": "सटीक प्रमाण पत्र संख्या दर्ज करें।",
                "what_if_missing": "मैनुअल सत्यापन की आवश्यकता होगी।",
            },
            "te": {
                "explanation": "ఆదాయ లేదా కుల ధృవీకరణ పత్రంపై ఉన్న సర్టిఫికేట్ సంఖ్య.",
                "why_required": "ఆన్‌లైన్ పోర్టల్ ద్వారా ధృవీకరణ కోసం అవసరం.",
                "what_to_enter": "పత్రంపై ఉన్న ఖచ్చితమైన నంబర్ నమోదు చేయండి.",
                "what_if_missing": "మాన్యువల్ పరిశీలన అవసరం కావచ్చు.",
            },
        },
    },
    {
        "field_key": "bank_account",
        "label": "Bank Account / IFSC Code",
        "field_type": "text",
        "required": True,
        "validation_rule": "Active bank account + 11-character IFSC",
        "hints": ["bank", "ifsc", "account"],
        "vault_keys": ["bank_account", "ifsc"],
        "supporting_document": "Bank Passbook (First Page)",
        "explanations": {
            "en": {
                "explanation": "Your Aadhaar-seeded bank account number and branch IFSC code.",
                "why_required": "Used to transfer scholarship or welfare funds directly via DBT.",
                "what_to_enter": "Enter account number and 11-character IFSC from your passbook.",
                "what_if_missing": "Approved funds cannot be disbursed.",
            },
            "hi": {
                "explanation": "आपका आधार-लिंक्ड बैंक खाता नंबर और IFSC कोड।",
                "why_required": "डीबीटी के माध्यम से सीधे धनराशि भेजने के लिए।",
                "what_to_enter": "पासबुक से खाता नंबर और 11 अंकों का IFSC दर्ज करें।",
                "what_if_missing": "स्वीकृत राशि प्राप्त नहीं होगी।",
            },
            "te": {
                "explanation": "మీ ఆధార్-లింక్డ్ బ్యాంక్ ఖాతా నంబర్ మరియు IFSC కోడ్.",
                "why_required": "DBT ద్వారా నేరుగా నిధులు జమ చేయడానికి అవసరం.",
                "what_to_enter": "పాస్‌బుక్ ప్రకారం ఖాతా నంబర్ మరియు 11 అక్షరాల IFSC నమోదు చేయండి.",
                "what_if_missing": "నిధులు జమ చేయడం సాధ్యం కాదు.",
            },
        },
    },
]

_ALLOWED_FORM_TYPES = {"application/pdf", "image/jpeg", "image/jpg", "image/png", "text/plain", DOCX_MIME}
_MAX_FORM_BYTES = 10 * 1024 * 1024

for _key, _label, _keys, _support in (
    ("address", "Residential Address", ["address", "aadhaar_address", "residential_address", "permanent_address"], "Aadhaar Card / Residence Certificate"),
    ("gender", "Gender", ["gender", "sex"], "Aadhaar Card / Applicant Profile"),
    ("pan_number", "PAN Number", ["pan_number", "pan", "permanent_account_number"], "PAN Card"),
):
    _FIELD_DEFINITIONS.append({
        "field_key": _key,
        "label": _label,
        "field_type": "text",
        "required": False,
        "validation_rule": "Verify against the original supporting document.",
        "hints": [_key.replace("_", " ")],
        "vault_keys": _keys,
        "supporting_document": _support,
        "explanations": {
            "en": {"explanation": f"{_label} found in your profile or Document Vault.", "why_required": "The uploaded form may request this detail.", "what_to_enter": "Review the mapped value against the original document.", "what_if_missing": "Enter it manually if the official form requires it."},
            "hi": {"explanation": f"आपके प्रोफ़ाइल या दस्तावेज़ वॉल्ट में {_label} उपलब्ध है।", "why_required": "अपलोड किया गया फ़ॉर्म यह जानकारी माँग सकता है।", "what_to_enter": "मूल दस्तावेज़ से मिलान करके मान जाँचें।", "what_if_missing": "यदि आधिकारिक फ़ॉर्म में आवश्यक हो तो इसे स्वयं भरें।"},
            "te": {"explanation": f"మీ ప్రొఫైల్ లేదా డాక్యుమెంట్ వాల్ట్‌లో {_label} ఉంది.", "why_required": "అప్‌లోడ్ చేసిన ఫారమ్ ఈ వివరాన్ని అడగవచ్చు.", "what_to_enter": "అసలు పత్రంతో సరిపోల్చి విలువను తనిఖీ చేయండి.", "what_if_missing": "అధికారిక ఫారమ్‌లో అవసరమైతే స్వయంగా నమోదు చేయండి."},
        },
    })

# Canonicalize common labels before looking up private vault fields. Keep these
# aliases server-side; the source document and its personal values never go to the browser for matching.
_FORM_FIELD_ALIASES: dict[str, tuple[str, ...]] = {
    "full_name": ("applicant name", "candidate name", "student name", "name of applicant", "పేరు", "పూర్తి పేరు", "దరఖాస్తుదారు పేరు", "आवेदक का नाम", "पूरा नाम"),
    "father_or_spouse_name": ("father name", "guardian name", "పితృ పేరు", "తండ్రి పేరు", "తల్లి పేరు", "తల్లిదండ్రుల పేరు", "पिता का नाम", "अभिभावक का नाम"),
    "date_of_birth": ("dob", "birth date", "పుట్టిన తేదీ", "జనన తేదీ", "పుట్టినరోజు", "जन्म तिथि", "जन्मतिथि"),
    "annual_income": ("family income", "parent income", "తల్లిదండ్రుల ఆదాయం", "కుటుంబ వార్షిక ఆదాయం", "వార్షిక ఆదాయం", "पारिवारिक आय", "वार्षिक आय"),
    "aadhaar_last4": ("aadhaar number", "aadhar number", "uid number", "ఆధార్ సంఖ్య", "ఆధార్ నంబర్", "आधार संख्या", "आधार नंबर"),
    "pan_number": ("pan", "pan card number", "permanent account number", "pan no", "पాన్ సంఖ్య", "పాన్ నంబర్", "पैन नंबर", "पैन संख्या"),
    "address": ("residential address", "permanent address", "ఆధార్ చిరునామా", "పూర్తి చిరునామా", "చిరునామా", "स्थायी पता", "पूरा पता", "पता"),
    "gender": ("పురుషుడు/స్త్రీ", "లింగం", "लिंग", "sex"),
    "state": ("రాష్ట్రం", "రాష్ట్ర/కేంద్రపాలిత ప్రాంతం", "राज्य", "केंद्र शासित प्रदेश"),
    "district": ("జిల్లా", "మండలం", "జిల్లా/మండలం", "जिला", "तहसील"),
    "category": ("సామాజిక వర్గం", "కులం", "వర్గం", "सामाजिक वर्ग", "जाति", "श्रेणी"),
    "certificate_no": ("certificate number", "ధృవీకరణ పత్రం సంఖ్య", "సర్టిఫికేట్ సంఖ్య", "प्रमाणपत्र संख्या"),
    "bank_account": ("account number", "bank account number", "ifsc code", "బ్యాంక్ ఖాతా", "ఖాతా సంఖ్య", "ఐఎఫ్ఎస్సీ", "बैंक खाता", "खाता संख्या", "आईएफएससी"),
}


def _normalize_field_label(value: str) -> str:
    return re.sub(r"[\W_]+", " ", value.casefold(), flags=re.UNICODE).strip()


def _match_field_definition(label: str) -> dict[str, Any] | None:
    normalized = _normalize_field_label(label)
    for definition in _FIELD_DEFINITIONS:
        key = str(definition["field_key"])
        candidates = (key.replace("_", " "), str(definition["label"]), *definition.get("hints", ()), *definition.get("vault_keys", ()), *_FORM_FIELD_ALIASES.get(key, ()))
        for candidate in candidates:
            alias = _normalize_field_label(str(candidate))
            if alias and normalized == alias:
                return definition
    return None


class FormDraftUpdate(RequestModel):
    draft_payload: dict[str, Any] = Field(default_factory=dict)
    user_approved: bool = False
    status: str = Field(default="reviewed", pattern="^(draft|reviewed|approved|downloaded)$")


async def _extract_text_from_upload(
    file: UploadFile,
    ocr_url: str,
    timeout: float,
    gemini: GeminiDocumentService | None = None,
    language: str = "en",
    form_text: str = "",
) -> str:
    content_type = (file.content_type or "").split(";")[0].strip().lower()
    filename = file.filename or "form"
    if content_type and content_type not in _ALLOWED_FORM_TYPES:
        raise UnsupportedMediaTypeError(
            f"Unsupported form file type '{content_type}'. Allowed: PDF, JPG, PNG, TXT.",
            "unsupported_file_type",
        )
    raw = await file.read(_MAX_FORM_BYTES + 1)
    if len(raw) > _MAX_FORM_BYTES:
        raise PayloadTooLargeError("Form file exceeds maximum size of 10 MB", "file_too_large")
    if not raw:
        raise BadRequestError("Uploaded form file is empty", "empty_file")

    if content_type == "text/plain" or filename.lower().endswith(".txt"):
        return raw.decode("utf-8", errors="ignore")[:20000]

    if content_type == DOCX_MIME:
        try:
            import asyncio

            return await asyncio.to_thread(GeminiDocumentService._docx_text, raw)
        except Exception as exc:
            raise BadRequestError("Unable to read this Word document.", "invalid_docx") from exc

    ocr_error: Exception | None = None
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(
                f"{ocr_url.rstrip('/')}/ocr/extract",
                files={"file": (filename, raw, content_type or "application/pdf")},
                data={"languages": "eng+hin+tel"},
            )
        resp.raise_for_status()
        ocr_text = str(resp.json().get("text") or "")[:20000]
        if ocr_text.strip():
            return ocr_text
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Form OCR extraction fallback (%s)", type(exc).__name__)
        ocr_error = exc

    # OCR is the primary path so identical scans are parsed by a repeatable
    # text extractor. Use the vision model only when OCR cannot read the file.
    if gemini and gemini.available:
        try:
            analyzed = await gemini.analyze_form(raw, content_type, form_text, language)
            if analyzed.get("text"):
                return str(analyzed["text"])[:20000]
        except AIServiceError as exc:
            logger.warning("Gemini form analysis fallback (%s)", exc.error_code)

    if ocr_error is None:
        raise BadRequestError("No readable text was found in this form. Upload a clearer scan or paste the field labels.", "form_text_not_found")
    raise AIServiceError(
        "Document OCR is unavailable. Please retry after the OCR service is healthy.",
        "ocr_unavailable",
        status_code=503,
    ) from ocr_error


def _analyze_form_structure(raw_text: str, form_name: str) -> dict[str, Any]:
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    title = form_name
    issuing_authority = "Not explicitly stated in uploaded form"
    for ln in lines[:8]:
        if any(k in ln.lower() for k in ("government of", "department of", "ministry of", "board", "authority")):
            issuing_authority = ln[:140]
            break
    for ln in lines[:5]:
        if len(ln) > 6 and any(k in ln.lower() for k in ("application", "form", "scholarship", "certificate", "scheme")):
            title = ln[:140]
            break

    lowered = raw_text.lower()
    attachments: list[str] = []
    for doc_name, kw in [
        ("Aadhaar Card", "aadhaar"),
        ("Income Certificate", "income"),
        ("Caste / Community Certificate", "caste"),
        ("Bank Passbook", "bank"),
        ("Passport-size Photograph", "photo"),
        ("Domicile / Residence Certificate", "domicile"),
    ]:
        if kw in lowered:
            attachments.append(doc_name)

    return {
        "form_title": title,
        "issuing_authority": issuing_authority,
        "application_purpose": "Citizen benefit / welfare application preparation",
        "sections": ["Applicant Identity", "Socio-Economic & Residence Details", "Bank & Attachments", "Declaration"],
        "required_attachments": attachments,
        "signature_fields": ["Applicant Signature", "Date & Place"],
        "submission_instructions": "Review all mapped fields, attach supporting documents, and submit on the official .gov.in portal.",
    }


def _discover_dynamic_form_fields(raw_text: str) -> list[dict[str, Any]]:
    """Discover additional form labels without assuming a fixed government form schema."""
    discovered: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    label_pattern = re.compile(
        r"^\s*(?:\d+[.)]\s*)?(?P<label>[^:\n：]{2,90}?)"
        r"\s*(?::|：|_{2,}|\.{3,}|\[\s*\])\s*(?P<value>.*?)\s*$"
    )
    for line in raw_text.splitlines():
        match = label_pattern.match(line)
        if not match:
            continue
        raw_label = match.group("label").strip(" .:-_*")
        normalized_label = re.sub(r"\s+", " ", raw_label).strip()
        if len(normalized_label) < 2:
            continue
        lowered = normalized_label.lower()
        if any(word in lowered for word in ("government of", "application form", "instructions", "signature")):
            continue
        # Preserve Hindi/Telugu letters so dynamic non-English form fields remain distinct keys.
        field_key = re.sub(r"[^\w]+", "_", lowered, flags=re.UNICODE).strip("_")[:64]
        if not field_key or field_key in seen_keys:
            continue
        seen_keys.add(field_key)
        raw_value = match.group("value").strip(" .:_-")
        if raw_value and (set(raw_value) <= {"_", ".", "-", " "}):
            raw_value = ""
        marked_required = "*" in line or bool(re.search(r"\b(required|mandatory)\b", lowered))
        optional = bool(re.search(r"\b(optional)\b", lowered))
        discovered.append(
            {
                "field_key": field_key,
                "label": normalized_label,
                "field_type": "text",
                "required": marked_required and not optional,
                "validation_rule": "Review the value against the uploaded form instructions.",
                "hints": [lowered],
                "vault_keys": [field_key, normalized_label],
                "supporting_document": "Not specified by the uploaded form.",
                "extracted_value": raw_value or None,
                "explanations": {
                    "en": {
                        "explanation": "Field discovered from the uploaded form.",
                        "why_required": "Confirm whether this field is required by the issuing authority.",
                        "what_to_enter": "Enter the value exactly as requested on the official form.",
                        "what_if_missing": "Review the official form before submission.",
                    },
                    "hi": {
                        "explanation": "अपलोड किए गए फ़ॉर्म से पहचाना गया फ़ील्ड।",
                        "why_required": "जारी करने वाले प्राधिकरण से जाँचें कि यह फ़ील्ड आवश्यक है या नहीं।",
                        "what_to_enter": "आधिकारिक फ़ॉर्म में माँगी गई जानकारी दर्ज करें।",
                        "what_if_missing": "जमा करने से पहले आधिकारिक फ़ॉर्म की जाँच करें।",
                    },
                    "te": {
                        "explanation": "అప్‌లోడ్ చేసిన ఫారమ్‌లో గుర్తించిన ఫీల్డ్.",
                        "why_required": "ఈ ఫీల్డ్ అవసరమో అధికారిక సూచనల్లో నిర్ధారించండి.",
                        "what_to_enter": "అధికారిక ఫారమ్‌లో అడిగిన వివరాలను నమోదు చేయండి.",
                        "what_if_missing": "సమర్పించే ముందు అధికారిక ఫారమ్‌ను పరిశీలించండి.",
                    },
                },
            }
        )
    return discovered[:50]


def _identify_form_fields(raw_text: str) -> list[dict[str, Any]]:
    """Return a stable, deduplicated field inventory from extracted form text."""
    normalized_text = _normalize_field_label(raw_text)
    identified: dict[str, dict[str, Any]] = {}
    for definition in _FIELD_DEFINITIONS:
        key = str(definition["field_key"])
        candidates = (
            key.replace("_", " "),
            str(definition["label"]),
            *definition.get("hints", ()),
            *_FORM_FIELD_ALIASES.get(key, ()),
        )
        for candidate in candidates:
            normalized_candidate = _normalize_field_label(str(candidate))
            if normalized_candidate and re.search(
                rf"(?<!\w){re.escape(normalized_candidate)}(?!\w)", normalized_text
            ):
                identified[key] = {**definition, "required": False}
                break

    custom_fields: list[dict[str, Any]] = []
    custom_keys: set[str] = set()
    for field in _discover_dynamic_form_fields(raw_text):
        definition = _match_field_definition(field["label"])
        if definition is not None:
            key = str(definition["field_key"])
            entry = identified.setdefault(key, {**definition, "required": False})
            identified[key] = {
                **entry,
                "required": bool(entry.get("required") or field.get("required")),
                **({"extracted_value": field["extracted_value"]} if field.get("extracted_value") else {}),
            }
        elif field["field_key"] not in custom_keys:
            custom_keys.add(field["field_key"])
            custom_fields.append(field)
    return [*identified.values(), *custom_fields][:50]


@router.post("/extract", status_code=status.HTTP_201_CREATED, summary="Analyze form and map fields from Document Vault")
async def extract_and_map_form(
    current_user: CurrentUser,
    db: DbDep,
    settings: SettingsDep,
    storage: StorageDep,
    form_name: Annotated[str, Form()] = "Government Application Form",
    form_text: Annotated[str, Form()] = "",
    language: Annotated[str, Form()] = "en",
    source_document_id: Annotated[str | None, Form()] = None,
    file: Annotated[UploadFile | None, File()] = None,
) -> dict:
    lang = language if language in {"en", "hi", "te"} else "en"
    raw_text = form_text.strip()
    uploaded_bytes = b""
    if file is not None:
        uploaded_bytes = await file.read(_MAX_FORM_BYTES + 1)
        await file.seek(0)
        if len(uploaded_bytes) > _MAX_FORM_BYTES:
            raise PayloadTooLargeError("Form file exceeds maximum size of 10 MB", "file_too_large")
    fingerprint = hashlib.sha256(
        b"\0".join(
            (
                uploaded_bytes,
                raw_text.encode("utf-8"),
                re.sub(r"\s+", " ", form_name).strip().casefold().encode("utf-8"),
                lang.encode("ascii"),
                (source_document_id or "").encode("utf-8"),
            )
        )
    ).hexdigest()
    stable_form_id = str(uuid5(NAMESPACE_URL, f"jansaarthi-form:{current_user['id']}:{fingerprint}"))
    previous_draft = await db["form_extractions"].find_one(
        {"id": stable_form_id, "user_id": current_user["id"]}
    )
    if previous_draft:
        previous_draft.setdefault(
            "form_structure",
            _analyze_form_structure(previous_draft.get("form_name") or form_name, previous_draft.get("form_name") or form_name),
        )
        return previous_draft

    if file is not None:
        ocr_text = await _extract_text_from_upload(
            file,
            settings.ocr_service_url,
            settings.ocr_timeout_seconds,
            GeminiDocumentService(settings),
            lang,
            raw_text,
        )
        raw_text = f"{raw_text}\n{ocr_text}".strip() if raw_text else ocr_text
        if (not form_name or form_name == "Government Application Form") and file.filename:
            form_name = file.filename
    docs = await db["documents"].find({"user_id": current_user["id"]}).to_list(length=50)
    if source_document_id and not raw_text:
        src_doc = next((d for d in docs if str(d.get("id")) == str(source_document_id)), None)
        if src_doc:
            ext = src_doc.get("extracted_data") or {}
            raw_text = str(ext.get("OCR Text Preview") or json.dumps(ext))

    identified = _identify_form_fields(raw_text)
    if not identified:
        # If the provider and OCR cannot read the uploaded form, offer only values
        # already present in this user's vault. The client must review them; do not
        # imply that the uploaded form itself was successfully analyzed.
        vault_norms: set[str] = set()
        for doc in docs:
            ext = doc.get("extracted_data") if isinstance(doc.get("extracted_data"), dict) else {}
            ai_ext = doc.get("ai_metadata", {}).get("extracted_data", {}) if isinstance(doc.get("ai_metadata"), dict) else {}
            for key, value in {**ai_ext, **ext}.items():
                if isinstance(key, str) and value not in (None, "", [], {}):
                    vault_norms.add(_normalize_field_label(key))
        for definition in _FIELD_DEFINITIONS:
            candidates = (definition["field_key"].replace("_", " "), definition["label"], *definition.get("vault_keys", ()), *_FORM_FIELD_ALIASES.get(definition["field_key"], ()))
            if any(_normalize_field_label(str(candidate)) in vault_norms for candidate in candidates):
                identified.append(definition)
        if not identified:
            raise BadRequestError(
                "No form fields were recognized. Upload a clearer form or provide its field labels.",
                "form_fields_not_found",
            )

    mapped_fields: list[dict[str, Any]] = []
    missing_fields: list[dict[str, Any]] = []
    draft_payload: dict[str, Any] = {}

    for defn in identified:
        fkey = defn["field_key"]
        matched_val = defn.get("extracted_value")
        source_doc_id = None
        source_doc_name = None
        page_num = 1
        confidence = 0.0
        mapping_status = "USER_INPUT_REQUIRED"
        if matched_val is not None:
            confidence = 0.6
            source_doc_name = form_name
            mapping_status = "EXTRACTED_FROM_FORM_REVIEW_REQUIRED"

        for doc in docs:
            ext_primary = doc.get("extracted_data") if isinstance(doc.get("extracted_data"), dict) else {}
            ext_meta = (
                doc.get("ai_metadata", {}).get("extracted_data")
                if isinstance(doc.get("ai_metadata"), dict) and isinstance(doc.get("ai_metadata", {}).get("extracted_data"), dict)
                else {}
            )
            combined_ext = {**ext_meta, **ext_primary}
            for vk in defn["vault_keys"]:
                if combined_ext.get(vk):
                    matched_val = combined_ext[vk]
                    source_doc_id = doc.get("id")
                    source_doc_name = doc.get("file_name") or doc.get("original_filename") or "Document Vault"
                    page_num = int(combined_ext.get("page_number") or 1)
                    confidence = 1.0
                    mapping_status = "EXACT_FIELD_MATCH_FROM_DOCUMENT"
                    break
            if matched_val is None:
                normalized_vault = {
                    _normalize_field_label(str(key)): value
                    for key, value in combined_ext.items()
                    if isinstance(key, str) and value not in (None, "", [], {})
                }
                aliases = _FORM_FIELD_ALIASES.get(fkey, ())
                candidates = (fkey.replace("_", " "), defn["label"], *aliases)
                for candidate in candidates:
                    normalized_candidate = _normalize_field_label(candidate)
                    if normalized_candidate in normalized_vault:
                        matched_val = normalized_vault[normalized_candidate]
                        source_doc_id = doc.get("id")
                        source_doc_name = doc.get("file_name") or doc.get("original_filename") or "Document Vault"
                        page_num = int(combined_ext.get("page_number") or 1)
                        confidence = 1.0
                        mapping_status = "EXACT_FIELD_MATCH_FROM_DOCUMENT"
                        break
            if matched_val is not None:
                break
        if matched_val is None and current_user.get(fkey):
            matched_val = current_user.get(fkey)
            source_doc_name = "Citizen Profile"
            confidence = 0.78
            mapping_status = "PARTIALLY_MATCHED"

        if fkey == "aadhaar_last4" and matched_val is not None:
            digits = re.sub(r"\D", "", str(matched_val))
            if len(digits) >= 4:
                matched_val = f"XXXX-XXXX-{digits[-4:]}"

        expl = defn["explanations"][lang]
        base_entry = {
            "field_key": fkey,
            "label": defn["label"],
            "field_type": defn["field_type"],
            "required": defn["required"],
            "validation_rule": defn["validation_rule"],
            "supporting_document": defn["supporting_document"],
            "explanation": expl["explanation"],
            "why_required": expl["why_required"],
            "what_to_enter": expl["what_to_enter"],
            "what_if_missing": expl["what_if_missing"],
        }

        if matched_val is not None:
            draft_payload[fkey] = matched_val
            mapped_fields.append(
                {
                    **base_entry,
                    "value": matched_val,
                    "source_document_id": source_doc_id,
                    "source_document_name": source_doc_name,
                    "source_page": page_num,
                    "page_number": page_num,
                    "confidence": confidence,
                    "status": mapping_status,
                    "requires_manual_verification": True,
                }
            )
        else:
            missing_status = "MISSING_DOCUMENT" if defn["required"] else "USER_INPUT_REQUIRED"
            missing_fields.append(
                {
                    **base_entry,
                    "status": missing_status,
                    "reason": f"Not found in Document Vault ({defn['supporting_document']})",
                }
            )

    form_structure = _analyze_form_structure(raw_text, form_name)

    class _FormRepo(BaseRepository):
        table_name = "form_extractions"

    saved = await _FormRepo(db)._insert(
        {
            "id": stable_form_id,
            "user_id": current_user["id"],
            "form_name": re.sub(r"\s+", " ", form_name).strip()[:200],
            "source_document_id": source_document_id,
            "identified_fields": [
                {"field_key": d["field_key"], "label": d["label"], "required": d["required"], "field_type": d["field_type"]}
                for d in identified
            ],
            "mapped_fields": mapped_fields,
            "missing_fields": missing_fields,
            "draft_payload": draft_payload,
            "user_approved": False,
            "status": "draft",
            "created_at": utcnow().isoformat(),
            "updated_at": utcnow().isoformat(),
        }
    )
    saved["form_structure"] = form_structure
    if not raw_text:
        saved["analysis_notice"] = (
            "The uploaded form could not be read. This draft contains only matching values from your Document Vault; "
            "verify the form labels and every value before use."
        )
    return saved


@router.get("/", summary="List citizen form drafts")
async def list_forms(current_user: CurrentUser, db: DbDep) -> dict:
    rows = await db["form_extractions"].find({"user_id": current_user["id"]}).to_list(length=50)
    return {"items": rows, "total": len(rows)}


@router.get("/{form_id}", summary="Get a form draft")
async def get_form(form_id: str, current_user: CurrentUser, db: DbDep) -> dict:
    doc = await db["form_extractions"].find_one({"id": form_id, "user_id": current_user["id"]})
    if not doc:
        raise NotFoundError("Form draft not found", "form_not_found")
    return doc


@router.patch("/{form_id}", summary="Review, edit, and approve mapped form fields")
async def update_form(form_id: str, payload: FormDraftUpdate, current_user: CurrentUser, db: DbDep) -> dict:
    col = db["form_extractions"]
    existing = await col.find_one({"id": form_id, "user_id": current_user["id"]})
    if not existing:
        raise NotFoundError("Form draft not found", "form_not_found")
    merged = {**(existing.get("draft_payload") or {}), **payload.draft_payload}
    await col.update_one(
        {"id": form_id},
        {
            "$set": {
                "draft_payload": merged,
                "user_approved": payload.user_approved,
                "status": "approved" if payload.user_approved else payload.status,
                "updated_at": utcnow().isoformat(),
            }
        },
    )
    return await col.find_one({"id": form_id})


@router.get("/{form_id}/download", summary="Download reviewed form draft")
async def download_form(form_id: str, current_user: CurrentUser, db: DbDep) -> Response:
    col = db["form_extractions"]
    doc = await col.find_one({"id": form_id, "user_id": current_user["id"]})
    if not doc:
        raise NotFoundError("Form draft not found", "form_not_found")
    await col.update_one({"id": form_id}, {"$set": {"status": "downloaded", "updated_at": utcnow().isoformat()}})
    export_payload = {
        "notice": "JANSAARTHI-AI Draft Application Summary — Review before official portal submission.",
        "form_name": doc.get("form_name"),
        "user_approved": doc.get("user_approved"),
        "draft_payload": doc.get("draft_payload"),
        "mapped_fields": doc.get("mapped_fields"),
        "missing_fields": doc.get("missing_fields"),
    }
    return Response(
        content=json.dumps(export_payload, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="jansaarthi-form-{form_id[:8]}.json"'},
    )
