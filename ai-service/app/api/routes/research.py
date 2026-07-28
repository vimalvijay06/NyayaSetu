"""
API Route — Agent 4: Legal Research & Precedents
"""

import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.agents.member2.legal_research_agent import LegalResearchAgent
from app.schemas.agent_result import AgentResponse
from app.schemas.case_state import CaseState
from app.core.enums import AgentStatus

class ResearchRequest(BaseModel):
    """Specific request model to enforce CaseState schema in Swagger."""
    case_state: CaseState


logger = logging.getLogger(__name__)
router = APIRouter()
agent = LegalResearchAgent()


@router.post("/research", response_model=AgentResponse)
async def process_research(request: ResearchRequest) -> AgentResponse:
    """Retrieve verified legal statutes and precedents."""
    if not request.case_state:
        logger.error("Missing case_state in request payload.")
        raise HTTPException(status_code=400, detail="Missing case_state in request.")

    try:
        agent_result, updated_state = await agent.process(request.case_state)
        
        # We still return 200 OK because AgentResult encapsulates the ERROR state gracefully.
        return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)
    except Exception as e:
        logger.error(f"Unexpected error in /research route: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error during legal research.")
