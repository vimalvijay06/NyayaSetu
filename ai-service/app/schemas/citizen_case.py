"""
NyayaSetu AI Service — Citizen Case Schema
===========================================
Specific schema extensions for citizen legal assistance workflow.
"""

from typing import Any, Dict, List, Optional
from datetime import datetime
from pydantic import BaseModel, Field

from app.core.enums import CaseCategory, InputType, WorkflowType


class CitizenCaseCreate(BaseModel):
    """Payload to initiate a citizen legal assistance case."""
    user_id: Optional[str] = None
    case_category: CaseCategory
    problem_description: str
    amount_disputed: Optional[float] = None
    incident_date: Optional[datetime] = None
    language: str = "en"
    input_type: InputType = InputType.TEXT


class CitizenCaseResponse(BaseModel):
    """Response view for citizen case."""
    case_id: str
    workflow_type: WorkflowType = WorkflowType.CITIZEN
    case_category: CaseCategory
    problem_description: str
    extracted_facts: Optional[Dict[str, Any]] = None
    missing_information: Optional[List[str]] = None
    created_at: datetime
