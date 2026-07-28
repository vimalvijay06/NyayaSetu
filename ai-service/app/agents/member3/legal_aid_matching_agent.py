"""
MEMBER 3 — AGENT 7: LEGAL AID & AUTHORITY MATCHING AGENT
=========================================================
Route verified cases to the correct real-world authority / legal-aid provider
using a deterministic directory lookup (Tamil Nadu seed) with nearest-office fallback.

CRITICAL RULE:
Recommend or identify an appropriate route.
Must NOT claim "A lawyer has officially been appointed" unless a real authorised system confirms it.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple, Union

from app.agents.member3.db.repository import Member3Repository, repository
from app.agents.member3.schemas import (
    CaseActionPayload,
    CaseType,
    LegalAidMatchingResult,
    UserType,
)
from app.agents.member3.utils import case_state_to_action_payload
from app.core.constants import AGENT_LEGAL_AID_MATCHING
from app.core.enums import AgentStatus, LegalAidRouteType, WorkflowType
from app.schemas.agent_result import AgentResult
from app.schemas.case_state import CaseState, LegalAidRoute


# Map directory authority_type → shared LegalAidRouteType enum
_AUTHORITY_TO_ROUTE: Dict[str, LegalAidRouteType] = {
    "consumer_commission": LegalAidRouteType.CONSUMER_FORUM,
    "labour_department": LegalAidRouteType.LABOUR_AUTHORITY,
    "epfo": LegalAidRouteType.LABOUR_AUTHORITY,
    "information_commission": LegalAidRouteType.RTI_AUTHORITY,
    "protection_officer": LegalAidRouteType.GRIEVANCE_AUTHORITY,
    "dlsa": LegalAidRouteType.DLSA,
    "revenue_court": LegalAidRouteType.GRIEVANCE_AUTHORITY,
    "rent_controller": LegalAidRouteType.GRIEVANCE_AUTHORITY,
}


class LegalAidMatchingAgent:
    """Agent 7: Legal Aid & Authority Matching."""

    def __init__(self, repo: Optional[Member3Repository] = None):
        self.agent_name = AGENT_LEGAL_AID_MATCHING
        self.repo = repo or repository

    async def match(self, payload: CaseActionPayload) -> LegalAidMatchingResult:
        """§3.2 contract: match case → authority."""
        # Force DLSA for undertrial
        case_type = payload.case_type
        if payload.user_type == UserType.UNDERTRIAL:
            case_type = CaseType.UNDERTRIAL_BAIL

        authority = self.repo.find_authority(
            case_type=case_type,
            district=payload.district,
            state=payload.state or "Tamil Nadu",
        )
        next_step = self.repo.recommended_next_step(case_type)
        return LegalAidMatchingResult(
            case_id=payload.case_id,
            authority=authority,
            recommended_next_step=next_step,
        )

    async def process(self, case_state: Union[CaseState, Dict[str, Any]]) -> Tuple[AgentResult, CaseState]:
        """Pipeline entry — accepts CaseState (or dict) and enriches legal_aid_route."""
        if isinstance(case_state, dict):
            state = CaseState.model_validate(case_state)
        else:
            state = case_state

        updated_state = state.model_copy(deep=True)
        payload = CaseActionPayload.model_validate(case_state_to_action_payload(updated_state))
        matching = await self.match(payload)

        route_type = _AUTHORITY_TO_ROUTE.get(
            matching.authority.type,
            LegalAidRouteType.OTHER,
        )
        if updated_state.workflow_type == WorkflowType.UNDERTRIAL:
            route_type = LegalAidRouteType.DLSA

        route = LegalAidRoute(
            route_type=route_type,
            organisation_name=matching.authority.name,
            district=updated_state.district or matching.authority.jurisdiction,
            state=payload.state or "Tamil Nadu",
            contact_details={
                "phone": matching.authority.phone,
                "email": matching.authority.email,
                "address": matching.authority.address,
                "authority_type": matching.authority.type,
                "distance_km": matching.authority.distance_km,
            },
            notes=(
                f"{matching.recommended_next_step} "
                "Route is a recommendation only — not a confirmed lawyer appointment."
            ),
        )
        updated_state.legal_aid_route = route

        explanation = (
            f"Matched case to {matching.authority.name} "
            f"({matching.authority.type}) for {payload.case_type.value}. "
            f"Next step: {matching.recommended_next_step}"
        )

        result = AgentResult(
            agent_name=self.agent_name,
            case_id=updated_state.case_id,
            status=AgentStatus.SUCCESS,
            data={
                "legal_aid_route": route.model_dump(),
                "matching": matching.model_dump(),
            },
            explanation=explanation,
            human_review_required=False,
        )
        return result, updated_state
