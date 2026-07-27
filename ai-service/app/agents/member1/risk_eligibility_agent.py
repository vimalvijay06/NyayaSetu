"""
MEMBER 1 — AGENT 3: RISK & LEGAL ELIGIBILITY AGENT
===================================================
Owner: MEMBER 1
File: ai-service/app/agents/member1/risk_eligibility_agent.py

Operating Modes:
1. CITIZEN MODE: Preventive legal health check on documents (agreements, contracts). Flags ambiguous or concerning clauses. Explains WHY. Never declares "This contract is illegal".
2. UNDERTRIAL MODE: Evaluate verified case info using explicitly defined legal-review rules.
   Outputs: LEGAL_REVIEW_REQUIRED, MORE_INFORMATION_REQUIRED, NO_CURRENT_AUTOMATED_FLAG, HUMAN_REVIEW_REQUIRED.
   NEVER outputs: BAIL_GRANTED or BAIL_DENIED.
"""

from typing import List, Tuple
from app.core.constants import AGENT_RISK_ELIGIBILITY
from app.core.enums import AgentStatus, LegalReviewStatus, RiskSeverity, WorkflowType
from app.schemas.agent_result import AgentResult
from app.schemas.case_state import CaseState, RiskFlag


class RiskEligibilityAgent:
    """
    Agent 3: Risk & Legal Eligibility Agent.
    """

    def __init__(self):
        self.agent_name = AGENT_RISK_ELIGIBILITY

    async def process(self, case_state: CaseState) -> Tuple[AgentResult, CaseState]:
        """
        Process risk screening and legal eligibility.
        """
        updated_state = case_state.model_copy(deep=True)
        risk_flags: List[RiskFlag] = []

        if updated_state.workflow_type == WorkflowType.CITIZEN:
            # Placeholder health check for citizen documents
            if updated_state.problem_description and "deposit" in updated_state.problem_description.lower():
                risk_flags.append(
                    RiskFlag(
                        flag_type="POTENTIAL_DEPOSIT_RETENTION_RISK",
                        clause_text="Non-refundable deposit terms or delay in return",
                        flag_reason="Landlord obligation to refund security deposit within reasonable timeframe under standard rental laws",
                        severity=RiskSeverity.MEDIUM,
                        human_review_required=False
                    )
                )
            updated_state.risk_flags = risk_flags
            updated_state.legal_review_status = LegalReviewStatus.NO_CURRENT_AUTOMATED_FLAG
            explanation = "Document legal health check completed. Identified potential risk flags with explanations."

        elif updated_state.workflow_type == WorkflowType.UNDERTRIAL:
            # Undertrial screening rules evaluation
            verified = updated_state.verified_facts or {}
            custody_info = verified.get("custody_information", {})
            duration = custody_info.get("custody_duration_days", 0)

            if duration > 180:
                updated_state.legal_review_status = LegalReviewStatus.LEGAL_REVIEW_REQUIRED
                risk_flags.append(
                    RiskFlag(
                        flag_type="PROLONGED_CUSTODY_INDICATOR",
                        clause_text=f"Detention duration: {duration} days",
                        flag_reason="Custody duration exceeds 180 days; legal review for bail eligibility screening is recommended.",
                        severity=RiskSeverity.HIGH,
                        human_review_required=True
                    )
                )
                explanation = "Prolonged custody detected. Recommended for formal legal review by advocate/legal aid."
            else:
                updated_state.legal_review_status = LegalReviewStatus.NO_CURRENT_AUTOMATED_FLAG
                explanation = "Undertrial legal screening completed. No immediate automated review flags raised."

            updated_state.risk_flags = risk_flags

        else:
            updated_state.legal_review_status = LegalReviewStatus.INSUFFICIENT_INFORMATION
            explanation = "Workflow type unhandled."

        human_review = any(flag.human_review_required for flag in updated_state.risk_flags or []) or (
            updated_state.legal_review_status == LegalReviewStatus.HUMAN_REVIEW_REQUIRED
        )

        result = AgentResult(
            agent_name=self.agent_name,
            case_id=updated_state.case_id,
            status=AgentStatus.SUCCESS,
            data={
                "legal_review_status": updated_state.legal_review_status,
                "risk_flags_count": len(updated_state.risk_flags or [])
            },
            explanation=explanation,
            human_review_required=human_review
        )

        return result, updated_state
