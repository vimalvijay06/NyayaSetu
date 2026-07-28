"""
NyayaSetu AI Service — Enumerations
=====================================
Central enum definitions shared across all agents and schemas.

IMPORTANT: Any change to these enums must be coordinated across all
three team members, as changes affect the shared CaseState schema.
"""

from enum import Enum


# ============================================================
# Workflow
# ============================================================

class WorkflowType(str, Enum):
    """Primary NyayaSetu workflow types."""
    CITIZEN = "CITIZEN"
    UNDERTRIAL = "UNDERTRIAL"
    UNKNOWN = "UNKNOWN"



# ============================================================
# Input
# ============================================================

class InputType(str, Enum):
    """How the user provided their input."""
    TEXT = "TEXT"
    VOICE_TEXT = "VOICE_TEXT"        # Voice transcribed to text
    IMAGE = "IMAGE"
    PDF = "PDF"
    FIR = "FIR"
    COURT_ORDER = "COURT_ORDER"
    RENTAL_AGREEMENT = "RENTAL_AGREEMENT"
    INVOICE = "INVOICE"
    EMPLOYMENT_DOCUMENT = "EMPLOYMENT_DOCUMENT"
    RTI_DOCUMENT = "RTI_DOCUMENT"
    CNR = "CNR"
    OTHER = "OTHER"


# ============================================================
# Case Categories
# ============================================================

class CaseCategory(str, Enum):
    """Supported legal case categories."""
    RENTAL_DISPUTE = "RENTAL_DISPUTE"
    CONSUMER_DISPUTE = "CONSUMER_DISPUTE"
    SALARY_PF_GRIEVANCE = "SALARY_PF_GRIEVANCE"
    RTI_ASSISTANCE = "RTI_ASSISTANCE"
    AGREEMENT_REVIEW = "AGREEMENT_REVIEW"
    ELDERLY_SUPPORT = "ELDERLY_SUPPORT"
    UNDERTRIAL_SUPPORT = "UNDERTRIAL_SUPPORT"
    OTHER = "OTHER"
    UNKNOWN = "UNKNOWN"


# ============================================================
# Agent Status
# ============================================================

class AgentStatus(str, Enum):
    """Standard status returned by every agent."""
    SUCCESS = "SUCCESS"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"
    HUMAN_REVIEW_REQUIRED = "HUMAN_REVIEW_REQUIRED"
    NOT_IMPLEMENTED = "NOT_IMPLEMENTED"


# ============================================================
# Legal Review Status (Agent 3 output)
# ============================================================

class LegalReviewStatus(str, Enum):
    """
    Legal review status output from the Risk & Eligibility Agent.

    IMPORTANT:
    - BAIL_GRANTED and BAIL_DENIED are intentionally absent.
    - Final legal decisions belong to lawyers/courts only.
    """
    LEGAL_REVIEW_REQUIRED = "LEGAL_REVIEW_REQUIRED"
    MORE_INFORMATION_REQUIRED = "MORE_INFORMATION_REQUIRED"
    NO_CURRENT_AUTOMATED_FLAG = "NO_CURRENT_AUTOMATED_FLAG"
    HUMAN_REVIEW_REQUIRED = "HUMAN_REVIEW_REQUIRED"
    INSUFFICIENT_INFORMATION = "INSUFFICIENT_INFORMATION"


# ============================================================
# Priority (Agent 5 output)
# ============================================================

class PriorityLevel(str, Enum):
    """Case priority level."""
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    UNKNOWN = "UNKNOWN"


# ============================================================
# Case Readiness (Agent 5 output)
# ============================================================

class CaseReadiness(str, Enum):
    """Evidence and information completeness assessment."""
    READY = "READY"
    PARTIALLY_READY = "PARTIALLY_READY"
    NOT_READY = "NOT_READY"


# ============================================================
# Risk Severity (Agent 3 output)
# ============================================================

class RiskSeverity(str, Enum):
    """Severity of a risk flag."""
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFORMATIONAL = "INFORMATIONAL"


# ============================================================
# Draft Type (Agent 6 output)
# ============================================================

class DraftType(str, Enum):
    """Types of documents the Auto-Draft Agent can produce."""
    # Citizen
    COMPLAINT_LETTER = "COMPLAINT_LETTER"
    CONSUMER_COMPLAINT = "CONSUMER_COMPLAINT"
    RTI_DRAFT = "RTI_DRAFT"
    LEGAL_NOTICE_DRAFT = "LEGAL_NOTICE_DRAFT"
    REPRESENTATION = "REPRESENTATION"
    FOLLOW_UP_LETTER = "FOLLOW_UP_LETTER"
    # Undertrial
    CASE_BRIEF = "CASE_BRIEF"
    LEGAL_AID_SUMMARY = "LEGAL_AID_SUMMARY"
    LAWYER_REVIEW_PACKAGE = "LAWYER_REVIEW_PACKAGE"
    DRAFT_APPLICATION = "DRAFT_APPLICATION"
    OTHER = "OTHER"


# ============================================================
# Legal Aid Route Type (Agent 7 output)
# ============================================================

class LegalAidRouteType(str, Enum):
    """Types of legal-aid or grievance routing."""
    DLSA = "DLSA"                   # District Legal Services Authority
    TLSC = "TLSC"                   # Taluk Legal Services Committee
    SLSA = "SLSA"                   # State Legal Services Authority
    GRIEVANCE_AUTHORITY = "GRIEVANCE_AUTHORITY"
    CONSUMER_FORUM = "CONSUMER_FORUM"
    LABOUR_AUTHORITY = "LABOUR_AUTHORITY"
    RTI_AUTHORITY = "RTI_AUTHORITY"
    OTHER = "OTHER"
    UNKNOWN = "UNKNOWN"


# ============================================================
# Communication Channel (Agent 9)
# ============================================================

class CommunicationChannel(str, Enum):
    """Supported communication channels."""
    WEB = "WEB"
    SMS = "SMS"
    VOICE = "VOICE"
    EMAIL = "EMAIL"


# ============================================================
# Citizen Case Tracking Status (Agent 8)
# ============================================================

class CitizenCaseStatus(str, Enum):
    """Tracking states for citizen cases."""
    CASE_CREATED = "CASE_CREATED"
    ANALYSED = "ANALYSED"
    DRAFT_PREPARED = "DRAFT_PREPARED"
    SUBMITTED = "SUBMITTED"
    WAITING = "WAITING"
    FOLLOW_UP_DUE = "FOLLOW_UP_DUE"
    ESCALATION_RECOMMENDED = "ESCALATION_RECOMMENDED"
    RESOLVED = "RESOLVED"


# ============================================================
# Undertrial Case Tracking Status (Agent 8)
# ============================================================

class UndertrialCaseStatus(str, Enum):
    """Tracking states for undertrial cases."""
    CASE_CREATED = "CASE_CREATED"
    VERIFIED = "VERIFIED"
    LEGAL_REVIEW = "LEGAL_REVIEW"
    LEGAL_AID_ROUTED = "LEGAL_AID_ROUTED"
    ADVOCATE_REVIEW = "ADVOCATE_REVIEW"
    APPLICATION_PREPARED = "APPLICATION_PREPARED"
    HEARING = "HEARING"
    ORDER = "ORDER"
    NEXT_ACTION = "NEXT_ACTION"


# ============================================================
# Member 1 Workflow State Machine
# ============================================================

class Member1WorkflowState(str, Enum):
    """Explicit workflow states for Member 1 multi-agent state machine."""
    RECEIVED = "RECEIVED"
    INTAKE_PROCESSING = "INTAKE_PROCESSING"
    INTAKE_COMPLETE = "INTAKE_COMPLETE"
    NEEDS_MORE_INFORMATION = "NEEDS_MORE_INFORMATION"
    CASE_DATA_LOOKUP = "CASE_DATA_LOOKUP"
    CASE_DATA_AVAILABLE = "CASE_DATA_AVAILABLE"
    ECOURTS_HUMAN_ACTION_REQUIRED = "ECOURTS_HUMAN_ACTION_REQUIRED"
    WAITING_FOR_OFFICIAL_CASE_DATA = "WAITING_FOR_OFFICIAL_CASE_DATA"
    CASE_VERIFICATION_PROCESSING = "CASE_VERIFICATION_PROCESSING"
    CASE_VERIFICATION_COMPLETE = "CASE_VERIFICATION_COMPLETE"
    LEGAL_REASONING_PROCESSING = "LEGAL_REASONING_PROCESSING"
    LEGAL_REASONING_COMPLETE = "LEGAL_REASONING_COMPLETE"
    LEGAL_SCREENING_PROCESSING = "LEGAL_SCREENING_PROCESSING"
    HUMAN_REVIEW_REQUIRED = "HUMAN_REVIEW_REQUIRED"
    MEMBER1_COMPLETE = "MEMBER1_COMPLETE"
    FAILED_RETRYABLE = "FAILED_RETRYABLE"
    FAILED_FINAL = "FAILED_FINAL"


# ============================================================
# Case Data Provenance
# ============================================================

class CaseDataProvenance(str, Enum):
    """Provenance status tracking for retrieved case records."""
    MOCK = "MOCK"
    OFFICIAL_AUTHORIZED_API = "OFFICIAL_AUTHORIZED_API"
    OFFICIAL_USER_ASSISTED = "OFFICIAL_USER_ASSISTED"
    OFFICIAL_SMS_RESPONSE = "OFFICIAL_SMS_RESPONSE"
    UNVERIFIED_IMPORT = "UNVERIFIED_IMPORT"

