"""
API Route — Agent 6: Smart Auto-Draft Agent
"""

import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.agents.member2.smart_auto_draft_agent import SmartAutoDraftAgent
from app.schemas.agent_result import AgentResponse
from app.schemas.case_state import CaseState

logger = logging.getLogger(__name__)
router = APIRouter()
agent = SmartAutoDraftAgent()

class DraftRequest(BaseModel):
    """Specific request model to enforce CaseState schema in Swagger for Agent 6."""
    case_state: CaseState

@router.post("/draft", response_model=AgentResponse)
async def process_draft(request: DraftRequest) -> AgentResponse:
    """Generate professional legal drafts based on case state."""
    if not request.case_state:
        logger.error("Missing case_state in request payload.")
        raise HTTPException(status_code=400, detail="Missing case_state in request.")

    try:
        agent_result, updated_state = await agent.process(request.case_state)
        return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)
    except Exception as e:
        logger.error(f"Unexpected error in /draft route: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")
