"""
NyayaSetu AI Service — CaseState Schema
=========================================
The shared state that flows through the entire agent pipeline.

IMPORTANT: This is a shared contract. Any changes to this schema
must be coordinated across all three team members before merging
to the develop branch.

All fields are Optional unless explicitly required, to support
both incremental processing and partial data scenarios.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field

from app.core.enums import (
    CaseCategory,
    CaseReadiness,
    CommunicationChannel,
    InputType,
    LegalAidRouteType,
    LegalReviewStatus,
    PriorityLevel,
    RiskSeverity,
    WorkflowType,
)


# ============================================================
# Sub-models
# ============================================================

class DocumentInfo(BaseModel):
    """Metadata for an uploaded document."""
    document_id: Optional[str] = None
    file_name: Optional[str] = None
    document_type: Optional[InputType] = None
    file_path: Optional[str] = None
    ocr_text: Optional[str] = None
    upload_timestamp: Optional[datetime] = None


class LegalSource(BaseModel):
    """A retrieved and cited legal source."""
    source_name: Optional[str] = None
    document_title: Optional[str] = None
    court: Optional[str] = None
    date: Optional[str] = None
    citation: Optional[str] = None
    retrieved_text: Optional[str] = None
    relevance_score: Optional[float] = None


class Precedent(BaseModel):
    """A retrieved legal precedent / case judgment."""
    case_title: Optional[str] = None
    court: Optional[str] = None
    judgment_date: Optional[str] = None
    citation: Optional[str] = None
    summary: Optional[str] = None
    relevance_score: Optional[float] = None


class RiskFlag(BaseModel):
    """A risk or concern identified in a legal document."""
    flag_type: Optional[str] = None
    clause_text: Optional[str] = None
    flag_reason: Optional[str] = None
    severity: Optional[RiskSeverity] = None
    human_review_required: bool = False


class RiskFinding(BaseModel):
    """A risk or concern identified in a legal document, with metadata."""
    risk_type: Optional[str] = None
    severity: Optional[str] = None  # LOW, MEDIUM, HIGH, CRITICAL
    description: Optional[str] = None
    evidence: Optional[str] = None
    source: Optional[str] = None  # e.g., PROTOTYPE_SCREENING_RULE
    confidence_basis: Optional[str] = None
    human_review_required: bool = False


class DraftDocument(BaseModel):
    """An AI-generated draft legal document."""
    draft_id: Optional[str] = None
    draft_type: Optional[str] = None
    title: Optional[str] = None
    content: Optional[str] = None
    language: str = "en"
    disclaimer: str = (
        "AI-generated draft. Human/legal review required before formal use."
    )
    is_reviewed: bool = False
    created_at: Optional[datetime] = None


class LegalAidRoute(BaseModel):
    """A recommended legal-aid or grievance routing."""
    route_type: Optional[LegalAidRouteType] = None
    organisation_name: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    contact_details: Optional[Dict[str, Any]] = None
    notes: Optional[str] = None


class TimelineEvent(BaseModel):
    """A chronological event in the case timeline."""
    event_type: Optional[str] = None
    event_title: Optional[str] = None
    event_description: Optional[str] = None
    event_date: Optional[datetime] = None
    is_deadline: bool = False
    is_completed: bool = False


class Notification(BaseModel):
    """A notification queued for delivery."""
    channel: Optional[CommunicationChannel] = None
    recipient: Optional[str] = None
    message: Optional[str] = None
    is_sent: bool = False
    sent_at: Optional[datetime] = None


# ============================================================
# CaseState — Primary Shared Schema
# ============================================================

class CaseState(BaseModel):
    """
    The central case state that flows through the NyayaSetu agent pipeline.

    This schema is shared across all 9 agents and must remain compatible
    with the output of every agent.

    Workflow types:
    - CITIZEN: For ordinary citizens with everyday legal problems
    - UNDERTRIAL: For court case tracking and legal-aid support

    All agents read from and write to an enriched version of this state.
    The WorkflowOrchestrator routes execution based on workflow_type.
    """

    # ----------------------------------------------------------
    # Identity
    # ----------------------------------------------------------
    case_id: str = Field(default_factory=lambda: str(uuid4()))
    workflow_type: Optional[WorkflowType] = None
    user_id: Optional[str] = None
    language: str = "en"
    input_type: Optional[InputType] = None

    # ----------------------------------------------------------
    # Citizen-specific fields
    # ----------------------------------------------------------
    case_category: Optional[CaseCategory] = None
    problem_description: Optional[str] = None

    # ----------------------------------------------------------
    # Undertrial-specific fields
    # ----------------------------------------------------------
    cnr: Optional[str] = None
    fir_number: Optional[str] = None
    district: Optional[str] = None
    court: Optional[str] = None
    case_type: Optional[str] = None
    case_status: Optional[str] = None
    acts_sections: Optional[List[str]] = None

    # ----------------------------------------------------------
    # Documents
    # ----------------------------------------------------------
    documents: Optional[List[DocumentInfo]] = None

    # ----------------------------------------------------------
    # Agent 1 output — Extracted facts
    # ----------------------------------------------------------
    extracted_facts: Optional[Dict[str, Any]] = None

    # ----------------------------------------------------------
    # Agent 2 output — Verification
    # ----------------------------------------------------------
    verified_facts: Optional[Dict[str, Any]] = None
    discrepancies: Optional[List[str]] = None
    missing_information: Optional[List[str]] = None

    # ----------------------------------------------------------
    # Agent 2/4 output — Legal sources
    # ----------------------------------------------------------
    legal_sources: Optional[List[LegalSource]] = None

    # ----------------------------------------------------------
    # Agent 3 output — Risk and eligibility
    # ----------------------------------------------------------
    risk_flags: Optional[List[RiskFlag]] = None
    legal_review_status: Optional[LegalReviewStatus] = None
    risk_findings: Optional[List[RiskFinding]] = None
    eligibility_screening: Optional[Dict[str, Any]] = None
    screening_priority_score: Optional[int] = None

    # ----------------------------------------------------------
    # Agent 4 output — Precedents
    # ----------------------------------------------------------
    precedents: Optional[List[Precedent]] = None

    # ----------------------------------------------------------
    # Agent 5 output — Priority and actions
    # ----------------------------------------------------------
    priority_level: Optional[PriorityLevel] = None
    case_readiness: Optional[CaseReadiness] = None
    missing_documents: Optional[List[str]] = None
    missing_information: Optional[List[str]] = None
    recommended_actions: Optional[List[str]] = None
    legal_aid_required: bool = False
    escalation_required: bool = False
    next_step: Optional[str] = None

    # ----------------------------------------------------------
    # Agent 6 output — Drafts
    # ----------------------------------------------------------
    drafts: Optional[List[DraftDocument]] = None

    # ----------------------------------------------------------
    # Agent 7 output — Legal aid routing
    # ----------------------------------------------------------
    legal_aid_route: Optional[LegalAidRoute] = None

    # ----------------------------------------------------------
    # Agent 8 output — Tracking
    # ----------------------------------------------------------
    tracking_status: Optional[str] = None
    timeline_events: Optional[List[TimelineEvent]] = None

    # ----------------------------------------------------------
    # Agent 9 output — Explainability and communication
    # ----------------------------------------------------------
    explanations: Optional[List[str]] = None
    notifications: Optional[List[Notification]] = None

    # ----------------------------------------------------------
    # Human-in-the-loop gate
    # ----------------------------------------------------------
    human_review_required: bool = False

    # ----------------------------------------------------------
    # Metadata
    # ----------------------------------------------------------
    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

    class Config:
        use_enum_values = True
