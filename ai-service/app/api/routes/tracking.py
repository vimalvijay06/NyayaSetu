"""
API Route — Agent 8: Escalation & Tracking
"""

from fastapi import APIRouter
from app.agents.member3.escalation_tracking_agent import EscalationTrackingAgent
from app.schemas.agent_result import AgentRequest, AgentResponse

router = APIRouter()
agent = EscalationTrackingAgent()


@router.post("/tracking", response_model=AgentResponse)
async def process_tracking(request: AgentRequest) -> AgentResponse:
    """Track case lifecycle status and update timeline events."""
    agent_result, updated_state = await agent.process(request.case_state)
    return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)
