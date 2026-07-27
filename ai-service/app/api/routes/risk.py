"""
API Route — Agent 3: Risk & Legal Eligibility
"""

from fastapi import APIRouter
from app.agents.member1.risk_eligibility_agent import RiskEligibilityAgent
from app.schemas.agent_result import AgentRequest, AgentResponse

router = APIRouter()
agent = RiskEligibilityAgent()


@router.post("/risk", response_model=AgentResponse)
async def process_risk(request: AgentRequest) -> AgentResponse:
    """Analyze legal risks in documents and screen undertrial eligibility."""
    agent_result, updated_state = await agent.process(request.case_state)
    return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)
