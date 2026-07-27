"""
API Route — Agent 7: Legal Aid & Authority Matching
"""

from fastapi import APIRouter
from app.agents.member3.legal_aid_matching_agent import LegalAidMatchingAgent
from app.schemas.agent_result import AgentRequest, AgentResponse

router = APIRouter()
agent = LegalAidMatchingAgent()


@router.post("/legal-aid", response_model=AgentResponse)
async def process_legal_aid(request: AgentRequest) -> AgentResponse:
    """Identify appropriate legal aid organisation or grievance authority."""
    agent_result, updated_state = await agent.process(request.case_state)
    return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)
