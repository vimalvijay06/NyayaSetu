"""
MEMBER 3 — AGENT 8: ESCALATION & TRACKING AGENT
================================================
Owner: MEMBER 3
File: ai-service/app/agents/member3/escalation_tracking_agent.py

CITIZEN & UNDERTRIAL WORKFLOW LIFECYCLES:
Citizen: CASE_CREATED -> ANALYSED -> DRAFT_PREPARED -> SUBMITTED -> WAITING -> FOLLOW_UP_DUE -> ESCALATION_RECOMMENDED -> RESOLVED
Undertrial: CASE_CREATED -> VERIFIED -> LEGAL_REVIEW -> LEGAL_AID_ROUTED -> ADVOCATE_REVIEW -> APPLICATION_PREPARED -> HEARING -> ORDER -> NEXT_ACTION

Responsibilities:
Track case state, track deadlines, compare status, detect status changes, generate follow-up events, trigger communication events.
"""

from datetime import datetime, timedelta
from typing import List, Tuple
from app.core.constants import AGENT_ESCALATION_TRACKING
from app.core.enums import AgentStatus, CitizenCaseStatus, UndertrialCaseStatus, WorkflowType
from app.schemas.agent_result import AgentResult
from app.schemas.case_state import CaseState, TimelineEvent


class EscalationTrackingAgent:
    """
    Agent 8: Escalation & Tracking Agent.
    """

    def __init__(self):
        self.agent_name = AGENT_ESCALATION_TRACKING

    async def process(self, case_state: CaseState) -> Tuple[AgentResult, CaseState]:
        """
        Track state transitions, update case timeline, and schedule follow-up/escalation deadlines.
        """
        updated_state = case_state.model_copy(deep=True)
        timeline: List[TimelineEvent] = updated_state.timeline_events or []

        if updated_state.workflow_type == WorkflowType.CITIZEN:
            current_status = CitizenCaseStatus.DRAFT_PREPARED.value
            timeline.append(
                TimelineEvent(
                    event_type="STATE_CHANGE",
                    event_title="Draft Prepared & Ready for Review",
                    event_description="Auto-drafting completed. Pending user/legal review.",
                    event_date=datetime.utcnow(),
                    is_deadline=False,
                    is_completed=True
                )
            )
            timeline.append(
                TimelineEvent(
                    event_type="FOLLOW_UP_DEADLINE",
                    event_title="Follow-up due on representation submission",
                    event_description="Check status if response is not received within 15 days of filing.",
                    event_date=datetime.utcnow() + timedelta(days=15),
                    is_deadline=True,
                    is_completed=False
                )
            )

        elif updated_state.workflow_type == WorkflowType.UNDERTRIAL:
            current_status = UndertrialCaseStatus.LEGAL_AID_ROUTED.value
            timeline.append(
                TimelineEvent(
                    event_type="STATE_CHANGE",
                    event_title="Routed to DLSA Legal Aid Clinic",
                    event_description="Case brief compiled and forwarded for advocate assignment review.",
                    event_date=datetime.utcnow(),
                    is_deadline=False,
                    is_completed=True
                )
            )
            timeline.append(
                TimelineEvent(
                    event_type="HEARING_DEADLINE",
                    event_title="Upcoming Hearing Date Check",
                    event_description="Verify court hearing schedule and bail application status.",
                    event_date=datetime.utcnow() + timedelta(days=7),
                    is_deadline=True,
                    is_completed=False
                )
            )

        else:
            current_status = "UNKNOWN"

        updated_state.tracking_status = current_status
        updated_state.timeline_events = timeline

        result = AgentResult(
            agent_name=self.agent_name,
            case_id=updated_state.case_id,
            status=AgentStatus.SUCCESS,
            data={
                "tracking_status": current_status,
                "timeline_events_count": len(timeline)
            },
            explanation=f"Updated tracking state to '{current_status}' and appended timeline events.",
            human_review_required=False
        )

        return result, updated_state
