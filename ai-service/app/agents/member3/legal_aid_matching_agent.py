"""
MEMBER 3 — AGENT 7: LEGAL AID & AUTHORITY MATCHING AGENT
=========================================================
Owner: MEMBER 3
File: ai-service/app/agents/member3/legal_aid_matching_agent.py

Future responsibility:
Determine appropriate legal-aid or grievance route (DLSA, TLSC, SLSA, Grievance Authority)
based on location, district, case category, problem category, legal-aid need, workflow type.

CRITICAL RULE:
Recommend or identify an appropriate route.
Must NOT claim "A lawyer has officially been appointed" unless a real authorised system confirms it.
"""

from typing import Tuple
from app.core.constants import AGENT_LEGAL_AID_MATCHING
from app.core.enums import AgentStatus, LegalAidRouteType, WorkflowType
from app.schemas.agent_result import AgentResult
from app.schemas.case_state import CaseState, LegalAidRoute


class LegalAidMatchingAgent:
    """
    Agent 7: Legal Aid & Authority Matching Agent.
    """

    def __init__(self):
        self.agent_name = AGENT_LEGAL_AID_MATCHING

    async def process(self, case_state: CaseState) -> Tuple[AgentResult, CaseState]:
        """
        Identify and match the case to the relevant legal-aid authority or grievance forum.
        """
        updated_state = case_state.model_copy(deep=True)
        district = updated_state.district or "District HQ"

        if updated_state.workflow_type == WorkflowType.UNDERTRIAL:
            route = LegalAidRoute(
                route_type=LegalAidRouteType.DLSA,
                organisation_name=f"District Legal Services Authority ({district})",
                district=district,
                state="State Jurisdiction",
                contact_details={"helpdesk": "15100", "email": f"dlsa.{district.lower().replace(' ', '')}@legal-aid.gov.in"},
                notes="Eligible for free legal representation under Legal Services Authorities Act."
            )
            explanation = f"Matched to DLSA ({district}) for undertrial legal-aid representation."

        elif updated_state.workflow_type == WorkflowType.CITIZEN:
            category = updated_state.case_category
            if category == "CONSUMER_DISPUTE":
                route_type = LegalAidRouteType.CONSUMER_FORUM
                org = f"District Consumer Disputes Redressal Commission ({district})"
            elif category == "SALARY_PF_GRIEVANCE":
                route_type = LegalAidRouteType.LABOUR_AUTHORITY
                org = "Office of the Labour Commissioner"
            else:
                route_type = LegalAidRouteType.GRIEVANCE_AUTHORITY
                org = "Public Grievance Portal / DLSA Legal Aid Clinic"

            route = LegalAidRoute(
                route_type=route_type,
                organisation_name=org,
                district=district,
                state="State Jurisdiction",
                contact_details={"portal": "https://pgportal.gov.in"},
                notes="Recommended grievance submission route."
            )
            explanation = f"Matched to {org} based on case category and district."

        else:
            route = LegalAidRoute(
                route_type=LegalAidRouteType.UNKNOWN,
                organisation_name="General Legal Aid Clinic",
                notes="Generic legal-aid routing."
            )
            explanation = "Default legal-aid routing assigned."

        updated_state.legal_aid_route = route

        result = AgentResult(
            agent_name=self.agent_name,
            case_id=updated_state.case_id,
            status=AgentStatus.SUCCESS,
            data={"legal_aid_route": route.model_dump()},
            explanation=explanation,
            human_review_required=False
        )

        return result, updated_state
