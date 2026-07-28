"""
NyayaSetu AI Service — Member 1 High-Level Schemas
====================================================
API Request & Response models for Member 1 Orchestrator and endpoints.
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from app.core.enums import Member1WorkflowState, InputType, WorkflowType
from app.schemas.case_state import CaseState
from app.schemas.agent_result import AgentResult


class Member1ProcessRequest(BaseModel):
    """Payload for POST /api/member1/process."""
    text: Optional[str] = Field(None, description="Raw text or problem description")
    user_cnr: Optional[str] = Field(None, description="User provided CNR")
    input_type: InputType = Field(InputType.TEXT, description="Input format type")
    language: str = Field("en", description="Primary input language")
    workflow_id: Optional[str] = Field(None, description="Existing workflow_id if resuming")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional context metadata")


class OfficialResultImportRequest(BaseModel):
    """Payload for POST /api/agent2/cnr/import."""
    workflow_id: str = Field(..., description="ID of the paused workflow")
    cnr: str = Field(..., description="CNR number associated with the import")
    official_text: Optional[str] = Field(None, description="Official raw text response from eCourts")
    official_structured: Optional[Dict[str, Any]] = Field(None, description="Structured official JSON result")


class WorkflowStatusResponse(BaseModel):
    """Response model for GET /api/member1/workflows/{workflow_id}."""
    workflow_id: str = Field(..., description="Unique workflow ID")
    case_id: str = Field(..., description="Unique case ID")
    state: Member1WorkflowState = Field(..., description="Current state machine status")
    workflow_type: WorkflowType = Field(WorkflowType.UNKNOWN, description="Classified workflow type")
    completed_agents: List[str] = Field(default_factory=list, description="List of agents finished")
    human_action_required: bool = Field(False, description="Flag indicating user action needed")
    waiting_reason: Optional[str] = Field(None, description="Detailed reason for pause")
    errors: List[str] = Field(default_factory=list, description="Error codes encountered")
    case_state: Optional[CaseState] = Field(None, description="Current CaseState snapshot")
    agent_results: List[AgentResult] = Field(default_factory=list, description="All agent results generated")


class Member1Result(BaseModel):
    """Final combined output returned by Member 1 Orchestrator."""
    workflow_id: str = Field(..., description="Unique workflow tracking ID")
    case_id: str = Field(..., description="Unique case ID")
    workflow_type: WorkflowType = Field(WorkflowType.UNKNOWN, description="Classified workflow")
    current_state: Member1WorkflowState = Field(..., description="Final workflow state")
    completed_agents: List[str] = Field(default_factory=list, description="Executed agent list")
    human_action_required: bool = Field(False, description="Requires human verification action")
    next_action: Optional[str] = Field(None, description="Suggested next action for user")
    agent_results: List[AgentResult] = Field(default_factory=list, description="AgentResult objects")
    case_state: CaseState = Field(..., description="Final updated CaseState")
