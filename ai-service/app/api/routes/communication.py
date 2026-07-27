"""
API Route — Agent 9: Explainability & Communication
"""

from fastapi import APIRouter
from app.agents.member3.explainability_communication_agent import ExplainabilityCommunicationAgent
from app.schemas.agent_result import AgentRequest, AgentResponse

router = APIRouter()
agent = ExplainabilityCommunicationAgent()


@router.post("/communication", response_model=AgentResponse)
async def process_communication(request: AgentRequest) -> AgentResponse:
    """Generate explainability synthesis and queue notifications."""
    agent_result, updated_state = await agent.process(request.case_state)
    return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)
