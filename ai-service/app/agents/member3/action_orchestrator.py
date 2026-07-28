"""
Member 3 action orchestrator — Agent 7 → 8 → 9 for a single case payload.
"""

from __future__ import annotations

from typing import Optional

from app.agents.member3.escalation_tracking_agent import EscalationTrackingAgent
from app.agents.member3.explainability_communication_agent import ExplainabilityCommunicationAgent
from app.agents.member3.legal_aid_matching_agent import LegalAidMatchingAgent
from app.agents.member3.schemas import (
    CaseActionPayload,
    CaseActionResult,
    ExplanationOf,
    LanguagePreference,
    NotifyChannel,
    NotifyRequest,
)


async def handle_case_action(
    case_payload: CaseActionPayload,
    legal_aid_agent: Optional[LegalAidMatchingAgent] = None,
    tracking_agent: Optional[EscalationTrackingAgent] = None,
    communication_agent: Optional[ExplainabilityCommunicationAgent] = None,
) -> CaseActionResult:
    """
    End-to-end Member 3 flow:
    1. Match authority (Agent 7)
    2. Initialise timeline (Agent 8)
    3. Send confirmation notification (Agent 9)
    """
    legal_aid_agent = legal_aid_agent or LegalAidMatchingAgent()
    tracking_agent = tracking_agent or EscalationTrackingAgent()
    communication_agent = communication_agent or ExplainabilityCommunicationAgent()

    matching = await legal_aid_agent.match(case_payload)
    tracking = await tracking_agent.initialise_from_payload(case_payload)

    recipient = None
    if case_payload.contact:
        recipient = case_payload.contact.phone

    channel = NotifyChannel.SMS if recipient else NotifyChannel.DASHBOARD
    notification = await communication_agent.notify(
        NotifyRequest(
            case_id=case_payload.case_id,
            channel=channel,
            language=case_payload.language_preference or LanguagePreference.EN,
            explanation_of=ExplanationOf.AUTHORITY_SELECTION,
            recipient=recipient or case_payload.case_id,
            context={
                "case_id": case_payload.case_id,
                "priority": case_payload.priority.value,
                "priority_reason": case_payload.priority_reason,
                "authority_name": matching.authority.name,
                "authority_type": matching.authority.type,
                "recommended_next_step": matching.recommended_next_step,
                "state": tracking.current_state,
                "tracking_status": tracking.current_state,
                "case_type": case_payload.case_type.value,
                "district": case_payload.district,
            },
        )
    )

    return CaseActionResult(
        case_id=case_payload.case_id,
        matching=matching,
        tracking=tracking,
        notification=notification,
    )
