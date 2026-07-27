"""
API Route — Agent 5: Priority & Action Intelligence
"""

from fastapi import APIRouter
from app.agents.member2.priority_action_agent import PriorityActionAgent
from app.schemas.agent_result import AgentRequest, AgentResponse

router = APIRouter()
agent = PriorityActionAgent()


@router.post("/priority", response_model=AgentResponse)
async def process_priority(request: AgentRequest) -> AgentResponse:
    """Evaluate urgency, readiness, and recommended next actions."""
    agent_result, updated_state = await agent.process(request.case_state)
    return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)
