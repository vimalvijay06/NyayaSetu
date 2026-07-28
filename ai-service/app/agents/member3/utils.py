"""
Member 3 shared helpers — formatting, case-type mapping, optional geolocation.
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, Optional, Tuple

from app.agents.member3.schemas import CaseType, Priority, UserType
from app.core.enums import CaseCategory, PriorityLevel, WorkflowType
from app.schemas.case_state import CaseState


# Case-type → default authority type key used in the directory
CASE_TYPE_AUTHORITY_MAP: Dict[CaseType, str] = {
    CaseType.CONSUMER_COMPLAINT: "consumer_commission",
    CaseType.SALARY_ISSUE: "labour_department",
    CaseType.PF_ISSUE: "epfo",
    CaseType.RTI: "information_commission",
    CaseType.DOMESTIC_ABUSE: "protection_officer",
    CaseType.UNDERTRIAL_BAIL: "dlsa",
    CaseType.PROPERTY_DISPUTE: "revenue_court",
    CaseType.RENTAL_DISPUTE: "rent_controller",
    CaseType.ELDERLY_SUPPORT: "protection_officer",
    CaseType.OTHER: "dlsa",
}

# Default recommended next steps per case type
CASE_TYPE_NEXT_STEPS: Dict[CaseType, str] = {
    CaseType.CONSUMER_COMPLAINT: (
        "File complaint with the Form provided; attach purchase invoice, "
        "payment proof and photos of the defective product/service."
    ),
    CaseType.SALARY_ISSUE: (
        "Submit a written complaint to the Labour Department with salary slips, "
        "appointment letter and bank statements. Consider DLSA legal-aid if unpaid > 3 months."
    ),
    CaseType.PF_ISSUE: (
        "Raise a grievance on the EPFO Member Portal / UMANG app with UAN, "
        "passbook screenshots and employer details."
    ),
    CaseType.RTI: (
        "File a first appeal (if within time) or a second appeal / complaint "
        "before the State/Central Information Commission with RTI copy and proof of filing."
    ),
    CaseType.DOMESTIC_ABUSE: (
        "Contact the Protection Officer / Women Helpline 181. Keep FIR/complaint copies. "
        "This is a safety-critical matter — seek immediate human legal-aid support."
    ),
    CaseType.UNDERTRIAL_BAIL: (
        "Route case brief to DLSA for free legal representation. Do NOT claim a lawyer "
        "has been appointed until DLSA / court confirms assignment."
    ),
    CaseType.PROPERTY_DISPUTE: (
        "Approach the Sub-Registrar / Revenue Court with title documents, "
        "survey sketches and prior notices. Consider DLSA if eligible."
    ),
    CaseType.RENTAL_DISPUTE: (
        "Send a legal notice for deposit refund / illegal eviction, then approach "
        "the Rent Controller / Civil Court with rent receipts and agreement copy."
    ),
    CaseType.ELDERLY_SUPPORT: (
        "Contact the Maintenance Tribunal / Protection Officer under the Maintenance "
        "and Welfare of Parents and Senior Citizens Act. Helpline: 14567."
    ),
    CaseType.OTHER: (
        "Consult the nearest DLSA legal-aid clinic for guidance on the correct forum."
    ),
}


def normalize_district(district: Optional[str]) -> str:
    if not district:
        return ""
    return re.sub(r"\s+", " ", district.strip()).title()


def normalize_state(state: Optional[str]) -> str:
    if not state:
        return "Tamil Nadu"
    return re.sub(r"\s+", " ", state.strip()).title()


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two WGS84 points in kilometres."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(a)), 2)


def try_geocode(place: str, user_agent: str = "nyayasetu-app") -> Optional[Tuple[float, float]]:
    """
    Optional OpenStreetMap Nominatim geocode via GeoPy.
    Returns (lat, lon) or None if GeoPy unavailable / lookup fails.
    """
    try:
        from geopy.geocoders import Nominatim  # type: ignore
        from geopy.exc import GeocoderTimedOut, GeocoderServiceError  # type: ignore
    except ImportError:
        return None

    try:
        geolocator = Nominatim(user_agent=user_agent, timeout=5)
        location = geolocator.geocode(place)
        if location:
            return float(location.latitude), float(location.longitude)
    except (GeocoderTimedOut, GeocoderServiceError, Exception):
        return None
    return None


def case_category_to_case_type(category: Optional[str], workflow: Optional[str] = None) -> CaseType:
    """Map shared CaseCategory / workflow onto Member 3 CaseType."""
    if workflow and str(workflow).upper() == WorkflowType.UNDERTRIAL.value:
        return CaseType.UNDERTRIAL_BAIL

    mapping = {
        CaseCategory.CONSUMER_DISPUTE.value: CaseType.CONSUMER_COMPLAINT,
        CaseCategory.SALARY_PF_GRIEVANCE.value: CaseType.SALARY_ISSUE,
        CaseCategory.RTI_ASSISTANCE.value: CaseType.RTI,
        CaseCategory.ELDERLY_SUPPORT.value: CaseType.ELDERLY_SUPPORT,
        CaseCategory.RENTAL_DISPUTE.value: CaseType.RENTAL_DISPUTE,
        CaseCategory.UNDERTRIAL_SUPPORT.value: CaseType.UNDERTRIAL_BAIL,
        CaseCategory.AGREEMENT_REVIEW.value: CaseType.OTHER,
        CaseCategory.OTHER.value: CaseType.OTHER,
    }
    if not category:
        return CaseType.OTHER
    key = category if isinstance(category, str) else getattr(category, "value", str(category))
    return mapping.get(key, CaseType.OTHER)


def priority_level_to_priority(level: Optional[str]) -> Priority:
    mapping = {
        PriorityLevel.HIGH.value: Priority.HIGH,
        PriorityLevel.MEDIUM.value: Priority.MEDIUM,
        PriorityLevel.LOW.value: Priority.LOW,
        "CRITICAL": Priority.CRITICAL,
        "critical": Priority.CRITICAL,
    }
    if not level:
        return Priority.MEDIUM
    key = level if isinstance(level, str) else getattr(level, "value", str(level))
    return mapping.get(key, mapping.get(key.upper(), Priority.MEDIUM))


def case_state_to_action_payload(case_state: CaseState) -> Dict[str, Any]:
    """Build a CaseActionPayload-compatible dict from shared CaseState."""
    workflow = case_state.workflow_type
    user_type = (
        UserType.UNDERTRIAL
        if str(workflow).upper() == WorkflowType.UNDERTRIAL.value
        else UserType.CITIZEN
    )
    case_type = case_category_to_case_type(case_state.case_category, str(workflow) if workflow else None)
    priority = priority_level_to_priority(case_state.priority)
    reason = None
    if case_state.priority_reasons:
        reason = "; ".join(case_state.priority_reasons)

    drafts = []
    if case_state.drafts:
        for d in case_state.drafts:
            drafts.append(
                {
                    "type": d.draft_type or "draft",
                    "format": "pdf",
                    "url_or_path": d.draft_id,
                }
            )

    contact: Dict[str, Any] = {}
    if case_state.extracted_facts and isinstance(case_state.extracted_facts, dict):
        phone = case_state.extracted_facts.get("phone") or case_state.extracted_facts.get("contact_phone")
        email = case_state.extracted_facts.get("email")
        if phone:
            contact["phone"] = phone
        if email:
            contact["email"] = email

    return {
        "case_id": case_state.case_id,
        "user_type": user_type,
        "case_type": case_type,
        "district": case_state.district,
        "state": (case_state.verified_facts or {}).get("state") if case_state.verified_facts else "Tamil Nadu",
        "priority": priority,
        "priority_reason": reason,
        "verified_facts": case_state.verified_facts or {},
        "risk_report": {
            "legal_review_status": case_state.legal_review_status,
            "risk_flags": [f.model_dump() for f in (case_state.risk_flags or [])],
        },
        "draft_documents": drafts,
        "language_preference": (case_state.language or "en")[:2].lower(),
        "contact": contact or None,
        "cnr_number": case_state.cnr,
    }


def plain_language_fallback(
    language: str,
    explanation_of: str,
    context: Dict[str, Any],
) -> str:
    """Template-based explanations when Gemini is unavailable."""
    lang = (language or "en").lower()
    authority = context.get("authority_name") or context.get("organisation_name") or "the recommended authority"
    priority = context.get("priority") or "medium"
    reason = context.get("priority_reason") or context.get("reason") or ""
    state = context.get("state") or context.get("tracking_status") or "updated"
    case_id = context.get("case_id") or ""

    en = {
        "priority": (
            f"Your case {case_id} is marked {priority} priority"
            + (f" because {reason}." if reason else ".")
        ),
        "authority_selection": (
            f"Based on your case type and location, we recommend contacting {authority}. "
            f"This is a suggested route for information and filing — not a lawyer appointment."
        ),
        "reminder": (
            f"Reminder for case {case_id}: a follow-up deadline is approaching "
            f"(status: {state}). Please check your dashboard for next steps."
        ),
        "escalation": (
            f"Case {case_id} has been flagged for escalation because a deadline was missed "
            f"or the SLA is at risk. Please review the recommended next action on your dashboard."
        ),
        "status": (
            f"NyayaSetu update for case {case_id}: status is now '{state}'. "
            f"Log in to the dashboard for details."
        ),
    }
    ta = {
        "priority": (
            f"உங்கள் வழக்கு {case_id} {priority} முன்னுரிமையாக குறிக்கப்பட்டுள்ளது"
            + (f" ஏனெனில் {reason}." if reason else ".")
        ),
        "authority_selection": (
            f"உங்கள் வழக்கு வகை மற்றும் இடத்தின் அடிப்படையில், {authority} ஐ தொடர்பு கொள்ள பரிந்துரைக்கிறோம். "
            f"இது தகவல்/புகார் வழி — வழக்கறிஞர் நியமனம் அல்ல."
        ),
        "reminder": (
            f"வழக்கு {case_id} நினைவூட்டல்: பின்தொடர்வு காலக்கெடு அருகில் உள்ளது "
            f"(நிலை: {state}). அடுத்த படிகளுக்கு டாஷ்போர்டை பார்க்கவும்."
        ),
        "escalation": (
            f"வழக்கு {case_id} உயர்த்தல் பரிந்துரைக்கப்பட்டுள்ளது — காலக்கெடு தவறியது அல்லது SLA ஆபத்தில் உள்ளது. "
            f"டாஷ்போர்டில் அடுத்த செயலை சரிபார்க்கவும்."
        ),
        "status": (
            f"NyayaSetu புதுப்பிப்பு — வழக்கு {case_id}: நிலை '{state}'. "
            f"விவரங்களுக்கு டாஷ்போர்டில் உள்நுழையவும்."
        ),
    }
    hi = {
        "priority": (
            f"आपका मामला {case_id} {priority} प्राथमिकता पर चिह्नित है"
            + (f" क्योंकि {reason}." if reason else ".")
        ),
        "authority_selection": (
            f"आपके मामले के प्रकार और स्थान के आधार पर, हम {authority} से संपर्क करने का सुझाव देते हैं। "
            f"यह जानकारी/शिकायत मार्ग है — वकील की नियुक्ति नहीं।"
        ),
        "reminder": (
            f"मामला {case_id} अनुस्मारक: फॉलो-अप समय सीमा निकट है "
            f"(स्थिति: {state})। अगले कदमों के लिए डैशबोर्ड देखें।"
        ),
        "escalation": (
            f"मामला {case_id} एस्केलेशन के लिए चिह्नित है क्योंकि समय सीमा चूक गई या SLA जोखिम में है। "
            f"डैशबोर्ड पर अगली कार्रवाई देखें।"
        ),
        "status": (
            f"NyayaSetu अपडेट — मामला {case_id}: स्थिति '{state}'। "
            f"विवरण के लिए डैशबोर्ड पर लॉग इन करें।"
        ),
    }

    table = {"ta": ta, "hi": hi}.get(lang, en)
    key = explanation_of if explanation_of in table else "status"
    return table[key]
