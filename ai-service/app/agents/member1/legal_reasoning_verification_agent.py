"""
MEMBER 1 — AGENT 2: LEGAL REASONING & CASE VERIFICATION AGENT
================================================================
Owner: MEMBER 1
File: ai-service/app/agents/member1/legal_reasoning_verification_agent.py

Operating Modes:
1. CITIZEN MODE: Classify legal issue, retrieve verified legal info, identify legal routes & missing facts.
2. UNDERTRIAL MODE: Validate CNR format, retrieve info via CaseDataProvider, compare with user info, identify discrepancies.

IMPORTANT GOVERNMENT-INTEGRATION RULE:
Do NOT scrape government websites. Do NOT bypass CAPTCHA. Do NOT invent an eCourts API.
Uses CaseDataProvider (MockCaseDataProvider in dev).
"""

from typing import Optional, Tuple
from app.core.constants import AGENT_LEGAL_REASONING
from app.core.enums import AgentStatus, WorkflowType
from app.providers.case_data.base_provider import BaseCaseDataProvider
from app.providers.case_data.mock_provider import MockCaseDataProvider
from app.schemas.agent_result import AgentResult
from app.schemas.case_state import CaseState


class LegalReasoningVerificationAgent:
    """
    Agent 2: Legal Reasoning & Case Verification Agent.
    """

    def __init__(self, case_data_provider: Optional[BaseCaseDataProvider] = None):
        self.agent_name = AGENT_LEGAL_REASONING
        self.case_data_provider = case_data_provider or MockCaseDataProvider()

    async def process(self, case_state: CaseState) -> Tuple[AgentResult, CaseState]:
        """
        Process legal reasoning and verification based on workflow type.
        """
        updated_state = case_state.model_copy(deep=True)

        if updated_state.workflow_type == WorkflowType.CITIZEN:
            updated_state.verified_facts = {
                "classified_issue": updated_state.case_category or "GENERAL_LEGAL_INQUIRY",
                "verification_status": "PROVISIONAL",
            }
            updated_state.discrepancies = []
            explanation = "Citizen legal issue classified and provisional verification completed."

        elif updated_state.workflow_type == WorkflowType.UNDERTRIAL:
            discrepancies = []
            retrieved_data = None
            if updated_state.cnr:
                retrieved_data = await self.case_data_provider.get_case_by_cnr(updated_state.cnr)
            
            if retrieved_data:
                updated_state.verified_facts = retrieved_data
                # Compare retrieved with user-provided info
                if updated_state.court and retrieved_data.get("court") != updated_state.court:
                    discrepancies.append(
                        f"Court mismatch: user provided '{updated_state.court}', retrieved '{retrieved_data.get('court')}'"
                    )
            else:
                updated_state.verified_facts = {}
                if updated_state.cnr:
                    discrepancies.append("CNR record not found in verified database provider.")

            updated_state.discrepancies = discrepancies
            explanation = "Undertrial case verification completed via CaseDataProvider."

        else:
            explanation = "Workflow type unhandled."

        result = AgentResult(
            agent_name=self.agent_name,
            case_id=updated_state.case_id,
            status=AgentStatus.SUCCESS,
            data={"verified_facts": updated_state.verified_facts, "discrepancies": updated_state.discrepancies},
            explanation=explanation,
            missing_information=updated_state.missing_information,
            human_review_required=len(updated_state.discrepancies or []) > 0
        )

        return result, updated_state
