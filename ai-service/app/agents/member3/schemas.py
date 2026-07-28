"""
Member 3 — Action & Communication Layer contracts
=================================================
Pydantic models for Agents 7–9 that mirror the JSON contracts
agreed with Member 1 / Member 2, plus adapters to shared CaseState.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ------------------------------------------------------------
# Shared enums for Member 3 contract payloads
# ------------------------------------------------------------

class UserType(str, Enum):
    CITIZEN = "citizen"
    UNDERTRIAL = "undertrial"


class CaseType(str, Enum):
    CONSUMER_COMPLAINT = "consumer_complaint"
    SALARY_ISSUE = "salary_issue"
    PF_ISSUE = "pf_issue"
    RTI = "rti"
    DOMESTIC_ABUSE = "domestic_abuse"
    UNDERTRIAL_BAIL = "undertrial_bail"
    PROPERTY_DISPUTE = "property_dispute"
    RENTAL_DISPUTE = "rental_dispute"
    ELDERLY_SUPPORT = "elderly_support"
    OTHER = "other"


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class LanguagePreference(str, Enum):
    TA = "ta"
    EN = "en"
    HI = "hi"


class TimelineState(str, Enum):
    CASE_CREATED = "Case Created"
    DRAFT_GENERATED = "Draft Generated"
    SUBMITTED = "Submitted"
    PENDING = "Pending"
    REMINDER_SENT = "Reminder Sent"
    ESCALATED = "Escalated"
    RESOLVED = "Resolved"


class SlaStatus(str, Enum):
    ON_TRACK = "on_track"
    AT_RISK = "at_risk"
    BREACHED = "breached"


class NotifyChannel(str, Enum):
    SMS = "sms"
    VOICE = "voice"
    DASHBOARD = "dashboard"
    EMAIL = "email"


class ExplanationOf(str, Enum):
    PRIORITY = "priority"
    AUTHORITY_SELECTION = "authority_selection"
    REMINDER = "reminder"
    ESCALATION = "escalation"
    STATUS = "status"


class DeliveryStatus(str, Enum):
    QUEUED = "queued"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"


# ------------------------------------------------------------
# §3.1 Input from Agent 5
# ------------------------------------------------------------

class ContactInfo(BaseModel):
    phone: Optional[str] = None
    email: Optional[str] = None


class DraftDocumentRef(BaseModel):
    type: str
    format: str = "pdf"
    url_or_path: Optional[str] = None


class CaseActionPayload(BaseModel):
    """Payload Member 3 receives from Agent 5 (Priority & Action Planning)."""

    case_id: str
    user_type: UserType = UserType.CITIZEN
    case_type: CaseType = CaseType.OTHER
    district: Optional[str] = None
    state: Optional[str] = "Tamil Nadu"
    priority: Priority = Priority.MEDIUM
    priority_reason: Optional[str] = None
    verified_facts: Dict[str, Any] = Field(default_factory=dict)
    risk_report: Dict[str, Any] = Field(default_factory=dict)
    draft_documents: List[DraftDocumentRef] = Field(default_factory=list)
    language_preference: LanguagePreference = LanguagePreference.EN
    contact: Optional[ContactInfo] = None
    cnr_number: Optional[str] = None


# ------------------------------------------------------------
# §3.2 Agent 7 output
# ------------------------------------------------------------

class AuthorityInfo(BaseModel):
    name: str
    type: str
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    jurisdiction: Optional[str] = None
    distance_km: Optional[float] = None


class LegalAidMatchingResult(BaseModel):
    case_id: str
    authority: AuthorityInfo
    recommended_next_step: str


# ------------------------------------------------------------
# §3.3 Agent 8 output
# ------------------------------------------------------------

class TimelineEntry(BaseModel):
    state: str
    timestamp: datetime
    actor: str = "system"
    notes: Optional[str] = None


class TrackingSnapshot(BaseModel):
    case_id: str
    timeline: List[TimelineEntry] = Field(default_factory=list)
    next_deadline: Optional[datetime] = None
    sla_status: SlaStatus = SlaStatus.ON_TRACK
    escalation_count: int = 0
    current_state: Optional[str] = None


class UpdateStateRequest(BaseModel):
    case_id: str
    state: str
    actor: str = "system"
    notes: Optional[str] = None
    next_deadline: Optional[datetime] = None


# ------------------------------------------------------------
# §3.4 Agent 9 output
# ------------------------------------------------------------

class NotifyRequest(BaseModel):
    case_id: str
    channel: NotifyChannel = NotifyChannel.DASHBOARD
    language: LanguagePreference = LanguagePreference.EN
    message: Optional[str] = None
    explanation_of: ExplanationOf = ExplanationOf.STATUS
    recipient: Optional[str] = None
    # Structured context used when message is omitted (Gemini / template)
    context: Dict[str, Any] = Field(default_factory=dict)


class NotificationResult(BaseModel):
    case_id: str
    channel: NotifyChannel
    language: LanguagePreference
    message: str
    explanation_of: ExplanationOf
    sent_at: datetime
    delivery_status: DeliveryStatus


# ------------------------------------------------------------
# End-to-end action orchestrator response
# ------------------------------------------------------------

class CaseActionResult(BaseModel):
    case_id: str
    matching: LegalAidMatchingResult
    tracking: TrackingSnapshot
    notification: NotificationResult
