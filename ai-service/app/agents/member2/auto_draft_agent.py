"""
MEMBER 2 — AGENT 6: SMART AUTO-DRAFT AGENT
===========================================
Owner: MEMBER 2
File: ai-service/app/agents/member2/auto_draft_agent.py

CITIZEN & UNDERTRIAL MODES.
Citizen Drafts: Complaint letter, Consumer complaint, RTI draft, Legal notice draft, Representation, Follow-up letter.
Undertrial Drafts: Case brief, Legal-aid summary, Representation, Lawyer review package, Draft application.

CRITICAL SAFETY RULE:
Every formal generated draft MUST include:
"AI-generated draft. Human/legal review required before formal use."
"""

from typing import List, Tuple
from uuid import uuid4
from app.core.constants import AGENT_AUTO_DRAFT, LEGAL_DRAFT_DISCLAIMER
from app.core.enums import AgentStatus, WorkflowType
from app.schemas.agent_result import AgentResult
from app.schemas.case_state import CaseState, DraftDocument


class AutoDraftAgent:
    """
    Agent 6: Smart Auto-Draft Agent.
    """

    def __init__(self):
        self.agent_name = AGENT_AUTO_DRAFT

    async def process(self, case_state: CaseState) -> Tuple[AgentResult, CaseState]:
        """
        Generate legal draft placeholders grounded in case facts and legal sources.
        """
        updated_state = case_state.model_copy(deep=True)
        drafts: List[DraftDocument] = updated_state.drafts or []

        if updated_state.workflow_type == WorkflowType.CITIZEN:
            category = updated_state.case_category or "Legal Grievance"
            content = (
                f"FORMAL REPRESENTATION / COMPLAINT DRAFT\n"
                f"----------------------------------------\n"
                f"Subject: Grievance regarding {category}\n\n"
                f"Problem Summary: {updated_state.problem_description or 'Details provided in case record.'}\n\n"
                f"Demands/Remedies Sought:\n"
                f"1. Immediate resolution and response within 15 days.\n"
                f"2. Refund/Restitution as per applicable laws.\n\n"
                f"NOTICE: {LEGAL_DRAFT_DISCLAIMER}"
            )
            drafts.append(
                DraftDocument(
                    draft_id=str(uuid4()),
                    draft_type="COMPLAINT_LETTER",
                    title=f"Draft Complaint — {category}",
                    content=content,
                    language=updated_state.language or "en",
                    disclaimer=LEGAL_DRAFT_DISCLAIMER
                )
            )

        elif updated_state.workflow_type == WorkflowType.UNDERTRIAL:
            cnr = updated_state.cnr or "CN-PENDING"
            content = (
                f"LAWYER-READY CASE BRIEF & LEGAL AID SUMMARY\n"
                f"---------------------------------------------\n"
                f"CNR: {cnr}\n"
                f"FIR: {updated_state.fir_number or 'N/A'}\n"
                f"Court: {updated_state.court or 'N/A'}\n"
                f"Acts/Sections: {', '.join(updated_state.acts_sections or ['N/A'])}\n\n"
                f"Summary of Extracted Facts & Custody Record:\n"
                f"{updated_state.verified_facts or 'Pending verification.'}\n\n"
                f"NOTICE: {LEGAL_DRAFT_DISCLAIMER}"
            )
            drafts.append(
                DraftDocument(
                    draft_id=str(uuid4()),
                    draft_type="LAWYER_REVIEW_PACKAGE",
                    title=f"Lawyer Review Package — CNR {cnr}",
                    content=content,
                    language=updated_state.language or "en",
                    disclaimer=LEGAL_DRAFT_DISCLAIMER
                )
            )

        updated_state.drafts = drafts

        result = AgentResult(
            agent_name=self.agent_name,
            case_id=updated_state.case_id,
            status=AgentStatus.SUCCESS,
            data={"drafts_generated": len(drafts)},
            explanation=f"Generated draft document template. Mandatory legal review disclaimer attached.",
            human_review_required=True  # All formal drafts require human review before use
        )

        return result, updated_state
