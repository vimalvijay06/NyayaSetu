"""
API Route — Agent 8: Escalation & Tracking
==========================================
- POST /api/tracking                      — CaseState pipeline
- POST /api/tracking/update-state         — append timeline state
- GET  /api/tracking/{case_id}            — fetch timeline snapshot
- POST /agents/tracking/update-state      — master-prompt alias
- GET  /agents/tracking/{case_id}         — master-prompt alias
- POST /api/tracking/sla-scan             — run reminder/escalation scan once
"""

from fastapi import APIRouter

from app.agents.member3.escalation_tracking_agent import EscalationTrackingAgent
from app.agents.member3.scheduler.jobs import scan_sla_and_notify
from app.agents.member3.schemas import TrackingSnapshot, UpdateStateRequest
from app.schemas.agent_result import AgentRequest, AgentResponse
from app.schemas.case_state import CaseState

router = APIRouter()
agent = EscalationTrackingAgent()


def _parse_case_state(raw) -> CaseState:
    if isinstance(raw, CaseState):
        return raw
    return CaseState.model_validate(raw)


@router.post("/tracking", response_model=AgentResponse)
async def process_tracking(request: AgentRequest) -> AgentResponse:
    """Track case lifecycle status and update timeline events (CaseState)."""
    case_state = _parse_case_state(request.case_state)
    agent_result, updated_state = await agent.process(case_state)
    return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)


@router.post("/tracking/update-state", response_model=TrackingSnapshot)
@router.post("/agents/tracking/update-state", response_model=TrackingSnapshot, include_in_schema=False)
async def update_tracking_state(request: UpdateStateRequest) -> TrackingSnapshot:
    """Append a timeline state transition for a case."""
    return await agent.update_state(request)


@router.get("/tracking/{case_id}", response_model=TrackingSnapshot)
@router.get("/agents/tracking/{case_id}", response_model=TrackingSnapshot, include_in_schema=False)
async def get_tracking(case_id: str) -> TrackingSnapshot:
    """Return append-only timeline + SLA snapshot for a case."""
    return await agent.get_tracking(case_id)


@router.post("/tracking/sla-scan")
async def run_sla_scan() -> dict:
    """Manually trigger the reminder / escalation scan (also runs on APScheduler)."""
    return await scan_sla_and_notify()
