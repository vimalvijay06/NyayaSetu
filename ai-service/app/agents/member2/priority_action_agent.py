"""
MEMBER 2 — AGENT 5: PRIORITY & ACTION INTELLIGENCE AGENT
==========================================================
Owner: MEMBER 2
File: ai-service/app/agents/member2/priority_action_agent.py

CITIZEN MODE & UNDERTRIAL MODE.
Responsibilities: Determine Information completeness, Evidence readiness, Urgency, Possible next action, Missing evidence.

Output fields:
- priority: HIGH / MEDIUM / LOW
- case_readiness: COMPLETE / PARTIAL / INCOMPLETE
- recommended_actions: [...]
- priority_reasons: [...]

CRITICAL RULE:
Every priority result must explain WHY.
Do NOT generate fake values such as "73% chance of winning".
"""

from typing import List, Tuple
from app.core.constants import AGENT_PRIORITY_ACTION
from app.core.enums import AgentStatus, CaseReadiness, PriorityLevel, WorkflowType
from app.schemas.agent_result import AgentResult
from app.schemas.case_state import CaseState


class PriorityActionAgent:
    """
    Agent 5: Priority & Action Intelligence Agent.
    """

    def __init__(self):
        self.agent_name = AGENT_PRIORITY_ACTION

    async def process(self, case_state: CaseState) -> Tuple[AgentResult, CaseState]:
        """
        Evaluate urgency, readiness, and recommended next actions with explicit reasons.
        """
        updated_state = case_state.model_copy(deep=True)
        reasons: List[str] = []
        actions: List[str] = []

        if updated_state.workflow_type == WorkflowType.CITIZEN:
            if updated_state.missing_information and len(updated_state.missing_information) > 0:
                updated_state.case_readiness = CaseReadiness.PARTIAL
                reasons.append("Case information is partially complete; key documents or facts are pending.")
                actions.append("Provide proof of payment / contract agreement copy.")
                actions.append("Draft formal representation letter to party.")
                updated_state.priority = PriorityLevel.MEDIUM
            else:
                updated_state.case_readiness = CaseReadiness.COMPLETE
                reasons.append("All primary problem facts and documents have been provided.")
                actions.append("Issue formal legal notice / file grievance petition.")
                updated_state.priority = PriorityLevel.HIGH

        elif updated_state.workflow_type == WorkflowType.UNDERTRIAL:
            verified = updated_state.verified_facts or {}
            custody = verified.get("custody_information", {})
            duration = custody.get("custody_duration_days", 0)

            if duration > 180 or updated_state.human_review_required:
                updated_state.priority = PriorityLevel.HIGH
                reasons.append(f"High priority due to custody duration ({duration} days) requiring legal review screening.")
                actions.append("Prepare Advocate Review Brief.")
                actions.append("Route to District Legal Services Authority (DLSA).")
            else:
                updated_state.priority = PriorityLevel.MEDIUM
                reasons.append("Standard undertrial monitoring priority.")
                actions.append("Monitor upcoming hearing date updates.")

            updated_state.case_readiness = CaseReadiness.PARTIAL if updated_state.missing_information else CaseReadiness.COMPLETE

        else:
            updated_state.priority = PriorityLevel.LOW
            updated_state.case_readiness = CaseReadiness.INCOMPLETE
            reasons.append("Workflow unhandled.")

        updated_state.priority_reasons = reasons
        updated_state.recommended_actions = actions

        result = AgentResult(
            agent_name=self.agent_name,
            case_id=updated_state.case_id,
            status=AgentStatus.SUCCESS,
            data={
                "priority": updated_state.priority,
                "case_readiness": updated_state.case_readiness,
                "recommended_actions": actions,
                "reasons": reasons
            },
            explanation=f"Priority evaluated as {updated_state.priority}. Reasons: {'; '.join(reasons)}",
            human_review_required=False
        )

        return result, updated_state
