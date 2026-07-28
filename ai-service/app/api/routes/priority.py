"""
API Route — Agent 5: Priority & Action Intelligence
"""

import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.agents.member2.priority_action_agent import PriorityActionAgent
from app.schemas.agent_result import AgentResponse
from app.schemas.case_state import CaseState

logger = logging.getLogger(__name__)
router = APIRouter()
agent = PriorityActionAgent()


class PriorityRequest(BaseModel):
    """Specific request model to enforce CaseState schema in Swagger for Agent 5."""
    case_state: CaseState


@router.post("/priority", response_model=AgentResponse)
async def process_priority(request: PriorityRequest) -> AgentResponse:
    """Evaluate urgency, readiness, and recommended next actions."""
    if not request.case_state:
        logger.error("Missing case_state in request payload.")
        raise HTTPException(status_code=400, detail="Missing case_state in request.")

    try:
        agent_result, updated_state = await agent.process(request.case_state)
        return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)
    except Exception as e:
        logger.error(f"Unexpected error in /priority route: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error during priority evaluation.")
