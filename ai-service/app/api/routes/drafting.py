"""
API Route — Agent 6: Smart Auto-Draft
"""

from fastapi import APIRouter
from app.agents.member2.auto_draft_agent import AutoDraftAgent
from app.schemas.agent_result import AgentRequest, AgentResponse

router = APIRouter()
agent = AutoDraftAgent()


@router.post("/draft", response_model=AgentResponse)
async def process_draft(request: AgentRequest) -> AgentResponse:
    """Generate legal draft documents with mandatory disclaimer."""
    agent_result, updated_state = await agent.process(request.case_state)
    return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)
