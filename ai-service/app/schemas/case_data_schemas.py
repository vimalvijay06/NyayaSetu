"""
NyayaSetu AI Service — Canonical Case Data Schemas
===================================================
Canonical records returned by all CaseDataProviders.
"""

from typing import Any, Dict, List, Optional
from datetime import datetime
from pydantic import BaseModel, Field
from app.core.enums import CaseDataProvenance


class CaseDataRecord(BaseModel):
    """
    Canonical representation of retrieved case information.
    All CaseDataProviders (Mock, eCourts Assisted, SMS, Authorized API) return this model.
    """
    cnr: str = Field(..., description="Canonical 16-character alphanumeric CNR")
    case_number: Optional[str] = Field(None, description="Registration or Case Number")
    filing_number: Optional[str] = Field(None, description="Filing Number")
    registration_number: Optional[str] = Field(None, description="Registration Number")
    case_type: Optional[str] = Field(None, description="Type of Case (e.g. Bail Application)")

    court: Optional[str] = Field(None, description="Court Name")
    district: Optional[str] = Field(None, description="District")
    state: Optional[str] = Field(None, description="State")

    case_status: Optional[str] = Field(None, description="Current Case Status")
    next_hearing_date: Optional[str] = Field(None, description="Next Hearing Date (YYYY-MM-DD)")
    previous_hearing_date: Optional[str] = Field(None, description="Previous Hearing Date (YYYY-MM-DD)")

    fir_number: Optional[str] = Field(None, description="FIR Number")
    police_station: Optional[str] = Field(None, description="Police Station")

    acts_sections: List[str] = Field(default_factory=list, description="List of Acts and Sections")
    orders: List[Dict[str, Any]] = Field(default_factory=list, description="Order history metadata")
    custody_information: Optional[Dict[str, Any]] = Field(None, description="Custody and detention details")

    provider: str = Field("MOCK", description="Provider identifier (e.g. mock, ecourts_user_assisted, sms_pull, authorized_api)")
    source_authority: str = Field("Government eCourts Portal", description="Source legal authority description")
    source_status: CaseDataProvenance = Field(CaseDataProvenance.MOCK, description="Mandatory provenance classification")
    retrieved_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat() + "Z", description="Timestamp of retrieval")
    is_mock: bool = Field(True, description="Explicit flag indicating if data is synthetic/mock")
