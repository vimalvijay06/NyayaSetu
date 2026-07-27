"""
NyayaSetu AI Service — Undertrial Case Schema
==============================================
Specific schema definitions for undertrial & court case support workflow.
"""

from typing import Any, Dict, List, Optional
from datetime import datetime
from pydantic import BaseModel


class UndertrialCaseCreate(BaseModel):
    """Payload to initiate an undertrial case support request."""
    user_id: Optional[str] = None
    cnr: Optional[str] = None
    fir_number: Optional[str] = None
    court: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    acts_sections: Optional[List[str]] = None
    custody_status: Optional[str] = None
    language: str = "en"


class UndertrialCaseResponse(BaseModel):
    """Response view for undertrial case."""
    case_id: str
    cnr: Optional[str] = None
    fir_number: Optional[str] = None
    court: Optional[str] = None
    district: Optional[str] = None
    acts_sections: Optional[List[str]] = None
    available_custody_information: Optional[Dict[str, Any]] = None
    missing_information: Optional[List[str]] = None
    created_at: datetime
