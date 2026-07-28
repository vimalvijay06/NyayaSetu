"""
API Route — Agent 7: Legal Aid & Authority Matching
===================================================
- POST /api/legal-aid              — CaseState pipeline (shared contract)
- POST /api/legal-aid-matching     — §3 CaseActionPayload contract
- POST /agents/legal-aid-matching  — alias per Member 3 master prompt
"""

from fastapi import APIRouter

from app.agents.member3.legal_aid_matching_agent import LegalAidMatchingAgent
from app.agents.member3.schemas import CaseActionPayload, LegalAidMatchingResult, UserType
from app.core.enums import LegalAidRouteType, WorkflowType
from app.schemas.agent_result import AgentRequest, AgentResponse
from app.schemas.agent_result import AgentResult
from app.schemas.case_state import CaseState, LegalAidRoute

router = APIRouter()
agent = LegalAidMatchingAgent()

_AUTHORITY_TO_ROUTE = {
    "consumer_commission": LegalAidRouteType.CONSUMER_FORUM,
    "labour_department": LegalAidRouteType.LABOUR_AUTHORITY,
    "epfo": LegalAidRouteType.LABOUR_AUTHORITY,
    "information_commission": LegalAidRouteType.RTI_AUTHORITY,
    "protection_officer": LegalAidRouteType.GRIEVANCE_AUTHORITY,
    "dlsa": LegalAidRouteType.DLSA,
    "revenue_court": LegalAidRouteType.GRIEVANCE_AUTHORITY,
    "rent_controller": LegalAidRouteType.GRIEVANCE_AUTHORITY,
}


def _parse_case_state(raw) -> CaseState:
    if isinstance(raw, CaseState):
        return raw
    return CaseState.model_validate(raw)


@router.post("/legal-aid", response_model=AgentResponse)
async def process_legal_aid(request: CaseActionPayload) -> AgentResponse:
    """
    Identify appropriate legal aid organisation or grievance authority
    using the direct Agent 7 payload shown in Swagger.
    """
    matching = await agent.match(request)
    workflow_type = (
        WorkflowType.UNDERTRIAL
        if request.user_type == UserType.UNDERTRIAL
        else WorkflowType.CITIZEN
    )
    route_type = _AUTHORITY_TO_ROUTE.get(matching.authority.type, LegalAidRouteType.OTHER)
    if workflow_type == WorkflowType.UNDERTRIAL:
        route_type = LegalAidRouteType.DLSA

    updated_state = CaseState(
        case_id=request.case_id,
        workflow_type=workflow_type,
        district=request.district,
        case_type=request.case_type.value,
        language=request.language_preference.value,
        verified_facts=request.verified_facts,
        legal_aid_route=LegalAidRoute(
            route_type=route_type,
            organisation_name=matching.authority.name,
            district=request.district,
            state=request.state or "Tamil Nadu",
            contact_details={
                "phone": matching.authority.phone,
                "email": matching.authority.email,
                "address": matching.authority.address,
                "authority_type": matching.authority.type,
                "distance_km": matching.authority.distance_km,
            },
            notes=matching.recommended_next_step,
        ),
    )
    agent_result = AgentResult(
        agent_name=agent.agent_name,
        case_id=request.case_id,
        status="SUCCESS",
        data={"matching": matching.model_dump()},
        explanation=(
            f"Matched case to {matching.authority.name} "
            f"({matching.authority.type})."
        ),
        human_review_required=False,
    )
    return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)


@router.post("/legal-aid/case-state", response_model=AgentResponse)
async def process_legal_aid_case_state(request: AgentRequest) -> AgentResponse:
    """Shared pipeline route for Member 1/2 -> Member 3 handoff using `case_state`."""
    case_state = _parse_case_state(request.case_state)
    agent_result, updated_state = await agent.process(case_state)
    return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)


@router.post("/legal-aid-matching", response_model=LegalAidMatchingResult)
@router.post("/agents/legal-aid-matching", response_model=LegalAidMatchingResult, include_in_schema=False)
async def match_authority(payload: CaseActionPayload) -> LegalAidMatchingResult:
    """§3.2 contract endpoint — match verified case to authority directory."""
    return await agent.match(payload)
