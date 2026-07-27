"""
API Route — Agent 1: Universal Intake
"""

from fastapi import APIRouter
from app.agents.member1.intake_agent import IntakeAgent
from app.schemas.agent_result import AgentRequest, AgentResponse

router = APIRouter()
agent = IntakeAgent()


@router.post("/intake", response_model=AgentResponse)
async def process_intake(request: AgentRequest) -> AgentResponse:
    """Process raw input into structured case facts."""
    agent_result, updated_state = await agent.process(request.case_state)
    return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)
