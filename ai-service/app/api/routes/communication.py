"""
API Route — Agent 9: Explainability & Communication
===================================================
- POST /api/communication   — CaseState pipeline
- POST /api/notify          — §3.4 NotifyRequest contract
- POST /agents/notify       — master-prompt alias
- POST /api/case-action     — Agent 7→8→9 orchestrator
"""

from fastapi import APIRouter

from app.agents.member3.action_orchestrator import handle_case_action
from app.agents.member3.explainability_communication_agent import ExplainabilityCommunicationAgent
from app.agents.member3.schemas import CaseActionPayload, CaseActionResult, NotificationResult, NotifyRequest
from app.schemas.agent_result import AgentRequest, AgentResponse
from app.schemas.case_state import CaseState

router = APIRouter()
agent = ExplainabilityCommunicationAgent()


def _parse_case_state(raw) -> CaseState:
    if isinstance(raw, CaseState):
        return raw
    return CaseState.model_validate(raw)


@router.post("/communication", response_model=AgentResponse)
async def process_communication(request: AgentRequest) -> AgentResponse:
    """Generate explainability synthesis and queue notifications (CaseState)."""
    case_state = _parse_case_state(request.case_state)
    agent_result, updated_state = await agent.process(case_state)
    return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)


@router.post("/notify", response_model=NotificationResult)
@router.post("/agents/notify", response_model=NotificationResult, include_in_schema=False)
async def notify(request: NotifyRequest) -> NotificationResult:
    """§3.4 contract — generate explanation and deliver on a channel."""
    return await agent.notify(request)


@router.post("/case-action", response_model=CaseActionResult)
async def case_action(payload: CaseActionPayload) -> CaseActionResult:
    """End-to-end Member 3 flow: match → track → notify."""
    return await handle_case_action(payload)
