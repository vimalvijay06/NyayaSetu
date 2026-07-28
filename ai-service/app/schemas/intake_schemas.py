"""
Intake Schemas
==============
Pydantic schemas for Agent 1 intake request payloads and Gemini structured extraction outputs.
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator
from app.core.enums import CaseCategory, InputType, WorkflowType


class IntakeTextRequest(BaseModel):
    """Payload for POST /api/intake/text"""
    text: str = Field(..., description="Raw user input text description or extracted document text")
    language: Optional[str] = Field("en", description="User language preference")
    cnr: Optional[str] = Field(None, description="Optional CNR number entered by user")
    case_id: Optional[str] = Field(None, description="Optional existing case identifier")
    input_type: Optional[InputType] = Field(InputType.TEXT, description="Input modality")


class DateFact(BaseModel):
    """Key date extracted from user text."""
    label: str = Field(..., description="Date description/label e.g. vacated_date, incident_date, hearing_date")
    date_val: str = Field(..., description="Date string value e.g. 2026-06-10")


class FactItem(BaseModel):
    """Key-value fact item extracted from user text."""
    key: str = Field(..., description="Fact key identifier")
    value: str = Field(..., description="Fact text value")


class IntakeExtractionResult(BaseModel):
    """
    Structured JSON model returned by Gemini for Agent 1 intake extraction.
    Conforms strictly to standard Pydantic models for clean Gemini API schema generation.
    """
    workflow_type: str = Field(
        "UNKNOWN",
        description="Classified workflow type: 'CITIZEN', 'UNDERTRIAL', or 'UNKNOWN'"
    )
    case_category: str = Field(
        "UNKNOWN",
        description="Classified problem category e.g. RENTAL_DISPUTE, CONSUMER_DISPUTE, UNDERTRIAL_SUPPORT, OTHER, UNKNOWN"
    )
    problem_description: str = Field(
        "",
        description="Clean concise summary of the reported problem or case description"
    )
    cnr: Optional[str] = Field(
        None,
        description="Extracted 16-character CNR number if explicitly present in input, else null"
    )
    fir_number: Optional[str] = Field(
        None,
        description="Extracted FIR identifier if explicitly present in input, else null"
    )
    court: Optional[str] = Field(
        None,
        description="Extracted court name if explicitly present, else null"
    )
    district: Optional[str] = Field(
        None,
        description="Extracted district name if explicitly present, else null"
    )
    amount: Optional[float] = Field(
        None,
        description="Extracted monetary amount if explicitly present, else null"
    )
    important_dates: List[DateFact] = Field(
        default_factory=list,
        description="List of key dates explicitly mentioned"
    )
    acts_sections: List[str] = Field(
        default_factory=list,
        description="List of legal acts/sections explicitly mentioned in document/text (e.g. ['IPC 379'])"
    )
    custody_facts: List[FactItem] = Field(
        default_factory=list,
        description="List of custody facts explicitly mentioned"
    )
    extracted_facts: List[FactItem] = Field(
        default_factory=list,
        description="List of key extracted structured facts from user content"
    )
    missing_information: List[str] = Field(
        default_factory=list,
        description="List of critical missing facts required to properly evaluate the case"
    )
    language_detected: Optional[str] = Field(
        "en",
        description="Detected language code (e.g. 'en', 'hi')"
    )

    @field_validator("workflow_type", mode="before")
    @classmethod
    def validate_workflow_type(cls, v: Any) -> str:
        if not v:
            return "UNKNOWN"
        val_str = (v.value if hasattr(v, "value") else str(v)).upper().strip()
        if val_str in ("CITIZEN", "UNDERTRIAL"):
            return val_str
        return "UNKNOWN"

    @field_validator("case_category", mode="before")
    @classmethod
    def validate_case_category(cls, v: Any) -> str:
        if not v:
            return "UNKNOWN"
        val_str = (v.value if hasattr(v, "value") else str(v)).upper().strip()
        valid_categories = {c.value for c in CaseCategory}
        if val_str in valid_categories:
            return val_str
        return "OTHER"
