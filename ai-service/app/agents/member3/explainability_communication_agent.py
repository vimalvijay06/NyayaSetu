"""
MEMBER 3 — AGENT 9: EXPLAINABILITY & COMMUNICATION AGENT
=========================================================
Owner: MEMBER 3
File: ai-service/app/agents/member3/explainability_communication_agent.py

Two Major Responsibilities:
A. EXPLAINABILITY: Explain legal route, flagged clauses, review requirements, priority, missing info, verified sources, agent results.
B. COMMUNICATION: Future channels: Web dashboard, SMS, Phone/Voice response.
(Provider interfaces only during initialization — no Exotel SDK).
"""

from typing import List, Tuple
from app.core.constants import AGENT_EXPLAINABILITY_COMMUNICATION
from app.core.enums import AgentStatus, CommunicationChannel
from app.schemas.agent_result import AgentResult
from app.schemas.case_state import CaseState, Notification


class ExplainabilityCommunicationAgent:
    """
    Agent 9: Explainability & Communication Agent.
    """

    def __init__(self):
        self.agent_name = AGENT_EXPLAINABILITY_COMMUNICATION

    async def process(self, case_state: CaseState) -> Tuple[AgentResult, CaseState]:
        """
        Synthesise human-readable explanations across all previous agent steps
        and queue user/family notifications.
        """
        updated_state = case_state.model_copy(deep=True)
        explanations: List[str] = updated_state.explanations or []
        notifications: List[Notification] = updated_state.notifications or []

        # 1. Synthesise Explainability Summary
        explanations.append(
            f"Case Analysis Summary (Workflow: {updated_state.workflow_type}): "
            f"Priority set to {updated_state.priority} based on extracted facts. "
            f"Legal review status: {updated_state.legal_review_status}."
        )

        if updated_state.risk_flags:
            flag_summary = ", ".join([f.flag_type for f in updated_state.risk_flags if f.flag_type])
            explanations.append(f"Risk Flags Identified: {flag_summary}")

        if updated_state.legal_aid_route:
            explanations.append(
                f"Recommended Legal Aid Route: {updated_state.legal_aid_route.organisation_name} "
                f"({updated_state.legal_aid_route.route_type})"
            )

        if updated_state.missing_information:
            explanations.append(
                f"Missing Facts Requiring Attention: {', '.join(updated_state.missing_information)}"
            )

        # 2. Queue Communications / Notifications
        notifications.append(
            Notification(
                channel=CommunicationChannel.WEB,
                recipient=updated_state.user_id or "primary_user",
                message=f"Your NyayaSetu case status has been updated to: {updated_state.tracking_status}.",
                is_sent=False
            )
        )

        if updated_state.workflow_type == "UNDERTRIAL":
            # Privacy-aware family notification (no sensitive case details)
            notifications.append(
                Notification(
                    channel=CommunicationChannel.SMS,
                    recipient="authorised_family_contact",
                    message=f"NyayaSetu Update: Case reference {updated_state.cnr or 'Record'} update processed. Log in to dashboard for details.",
                    is_sent=False
                )
            )

        updated_state.explanations = explanations
        updated_state.notifications = notifications

        result = AgentResult(
            agent_name=self.agent_name,
            case_id=updated_state.case_id,
            status=AgentStatus.SUCCESS,
            data={
                "explanations_count": len(explanations),
                "queued_notifications_count": len(notifications)
            },
            explanation="Synthesised multi-agent explainability summary and queued privacy-aware notifications.",
            human_review_required=updated_state.human_review_required
        )

        return result, updated_state
