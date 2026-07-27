"""
API Route — Agent 2: Legal Reasoning & Case Verification
"""

from fastapi import APIRouter
from app.agents.member1.legal_reasoning_verification_agent import LegalReasoningVerificationAgent
from app.schemas.agent_result import AgentRequest, AgentResponse

router = APIRouter()
agent = LegalReasoningVerificationAgent()


@router.post("/reasoning", response_model=AgentResponse)
async def process_reasoning(request: AgentRequest) -> AgentResponse:
    """Execute legal reasoning and case information verification."""
    agent_result, updated_state = await agent.process(request.case_state)
    return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)
