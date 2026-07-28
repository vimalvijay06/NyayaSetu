from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class CitizenReasoningResult(BaseModel):
    """
    Structured model for Agent 2 reasoning output in CITIZEN mode.
    Validated as output of Gemini.
    """
    legal_issue: str = Field(..., description="Classification of the main legal issue")
    case_category: str = Field(..., description="The matching CaseCategory string")
    relevant_facts: List[str] = Field(default_factory=list, description="Extracted facts relevant to the legal routing")
    missing_information: List[str] = Field(default_factory=list, description="Crucial facts missing for legal review")
    possible_routes: List[str] = Field(default_factory=list, description="Available grievance/legal recourse routes")
    explanation: str = Field(..., description="Clear citizen-friendly explanation of the situation and next steps")
    source_references: List[str] = Field(default_factory=list, description="Statutes/Acts/Sections referenced")
    human_review_required: bool = Field(default=False, description="Flag indicating if immediate lawyer review is needed")


class FieldVerification(BaseModel):
    """
    Match/mismatch verification result for a single case field.
    """
    field: str = Field(..., description="Case state field name (e.g. fir_number)")
    provided_value: Optional[Any] = Field(None, description="Value provided by the user")
    provider_value: Optional[Any] = Field(None, description="Value retrieved from the CaseDataProvider")
    status: str = Field(..., description="Verification status: MATCH, MISMATCH, NOT_PROVIDED, NOT_AVAILABLE, UNVERIFIED")
    source: str = Field("MOCK", description="The source of validation data (e.g. MOCK, ECOURTS)")


class CaseVerificationResult(BaseModel):
    """
    Case verification summary returned by CaseDataService.
    """
    provider: str = Field(..., description="Active provider name")
    case_found: bool = Field(..., description="True if case record exists in provider")
    verified_facts: Dict[str, Any] = Field(default_factory=dict, description="Verified facts from the provider")
    discrepancies: List[FieldVerification] = Field(default_factory=list, description="List of mismatched fields")
    missing_information: List[str] = Field(default_factory=list, description="Missing case info details")
