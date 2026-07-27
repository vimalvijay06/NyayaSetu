"""
MEMBER 1 — AGENT 1: UNIVERSAL INTAKE AGENT
===========================================
Owner: MEMBER 1
File: ai-service/app/agents/member1/intake_agent.py

PURPOSE:
Convert raw user input into structured case information.

Supported Inputs:
- TEXT, VOICE-TRANSCRIBED TEXT, IMAGE, PDF, FIR, COURT ORDER,
  RENTAL AGREEMENT, INVOICE, EMPLOYMENT DOCUMENT, RTI DOCUMENT, CNR, OTHER

Supported Workflows:
- CITIZEN
- UNDERTRIAL

IMPORTANT:
Never invent missing information. Unknown information remains null or is included in missing_information.
"""

from typing import Tuple
from app.core.constants import AGENT_INTAKE
from app.core.enums import AgentStatus, WorkflowType
from app.schemas.agent_result import AgentResult
from app.schemas.case_state import CaseState


class IntakeAgent:
    """
    Agent 1: Universal Intake Agent.
    
    Transforms unstructured raw user inputs (multimodal) into structured facts.
    """

    def __init__(self):
        self.agent_name = AGENT_INTAKE

    async def process(self, case_state: CaseState) -> Tuple[AgentResult, CaseState]:
        """
        Process the incoming case state and populate initial extracted_facts and missing_information.
        
        Args:
            case_state: Current case state object.
            
        Returns:
            Tuple of (AgentResult, updated CaseState).
        """
        # Placeholder processing logic
        updated_state = case_state.model_copy(deep=True)
        
        if updated_state.workflow_type == WorkflowType.CITIZEN:
            updated_state.extracted_facts = {
                "raw_description": updated_state.problem_description,
                "category": updated_state.case_category,
                "amount": None,
                "important_dates": [],
                "documents_count": len(updated_state.documents) if updated_state.documents else 0
            }
            updated_state.missing_information = ["amount_disputed", "incident_date", "proof_documents"]
            explanation = "Citizen intake processed. Basic facts extracted, missing details identified."

        elif updated_state.workflow_type == WorkflowType.UNDERTRIAL:
            updated_state.extracted_facts = {
                "cnr": updated_state.cnr,
                "fir_number": updated_state.fir_number,
                "court": updated_state.court,
                "district": updated_state.district,
                "acts_sections": updated_state.acts_sections or []
            }
            missing = []
            if not updated_state.cnr:
                missing.append("cnr")
            if not updated_state.fir_number:
                missing.append("fir_number")
            if not updated_state.court:
                missing.append("court")
            updated_state.missing_information = missing
            explanation = "Undertrial intake processed. CNR and FIR identifiers mapped."

        else:
            explanation = "Workflow type unspecified during intake."

        result = AgentResult(
            agent_name=self.agent_name,
            case_id=updated_state.case_id,
            status=AgentStatus.SUCCESS,
            data=updated_state.extracted_facts or {},
            explanation=explanation,
            missing_information=updated_state.missing_information,
            human_review_required=False
        )

        return result, updated_state
