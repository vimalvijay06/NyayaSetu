"""
NyayaSetu AI Service — AgentResult Schema
==========================================
The standardised response contract returned by every agent.

IMPORTANT: This is a shared contract. Any changes must be
coordinated across all three team members.

Member 1 output → must be usable by Member 2.
Member 2 output → must be usable by Member 3.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.core.enums import AgentStatus

if TYPE_CHECKING:
    from app.schemas.case_state import CaseState, LegalSource


# ============================================================
# AgentResult — Shared Response Contract
# ============================================================

class AgentResult(BaseModel):
    """
    Standard result returned by every NyayaSetu agent.

    All agents must return this structure.
    """

    agent_name: str
    case_id: str
    status: AgentStatus = AgentStatus.NOT_IMPLEMENTED
    data: Dict[str, Any] = Field(default_factory=dict)
    explanation: Optional[str] = None
    sources: Optional[List[Any]] = None
    missing_information: Optional[List[str]] = None
    human_review_required: bool = False
    errors: Optional[List[str]] = None
    executed_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        use_enum_values = True


# ============================================================
# Standard API Request / Response wrappers
# ============================================================

class AgentRequest(BaseModel):
    """
    Standard request body for all agent API endpoints.
    """
    case_state: Any  # CaseState instance passed as payload


class AgentResponse(BaseModel):
    """
    Standard response from all agent API endpoints.
    """
    agent_result: AgentResult
    updated_case_state: Any
