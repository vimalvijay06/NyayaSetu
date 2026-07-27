"""
API Route — Agent 4: Legal Research & Precedents
"""

from fastapi import APIRouter
from app.agents.member2.legal_research_agent import LegalResearchAgent
from app.schemas.agent_result import AgentRequest, AgentResponse

router = APIRouter()
agent = LegalResearchAgent()


@router.post("/research", response_model=AgentResponse)
async def process_research(request: AgentRequest) -> AgentResponse:
    """Retrieve verified legal statutes and precedents."""
    agent_result, updated_state = await agent.process(request.case_state)
    return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)
