"""Domain enumerations shared across models, services and repositories."""

from __future__ import annotations

from enum import Enum


class UserRole(str, Enum):
    citizen = "citizen"
    admin = "admin"


class Gender(str, Enum):
    male = "male"
    female = "female"
    other = "other"


class SocialCategory(str, Enum):
    general = "general"
    obc = "obc"
    sc = "sc"
    st = "st"
    ews = "ews"


class DocumentType(str, Enum):
    aadhaar = "aadhaar"
    pan = "pan"
    income_certificate = "income_certificate"
    caste_certificate = "caste_certificate"
    domicile = "domicile"
    bank_passbook = "bank_passbook"
    land_record = "land_record"
    marksheet = "marksheet"
    disability_certificate = "disability_certificate"
    ration_card = "ration_card"
    photograph = "photograph"
    other = "other"


class DocumentStatus(str, Enum):
    uploaded = "uploaded"
    processing = "processing"
    processed = "processed"
    failed = "failed"


class ApplicationStatus(str, Enum):
    draft = "draft"
    submitted = "submitted"
    under_review = "under_review"
    documents_required = "documents_required"
    approved = "approved"
    rejected = "rejected"
    withdrawn = "withdrawn"


class EligibilityStatus(str, Enum):
    eligible = "eligible"
    not_eligible = "not_eligible"
    needs_more_info = "needs_more_info"
    source_data_incomplete = "source_data_incomplete"
    manual_verification_required = "manual_verification_required"


class NotificationType(str, Enum):
    info = "info"
    success = "success"
    warning = "warning"
    error = "error"


class ChatRole(str, Enum):
    user = "user"
    assistant = "assistant"
    system = "system"
