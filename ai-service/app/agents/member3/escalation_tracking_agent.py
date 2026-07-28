"""
MEMBER 3 — AGENT 8: ESCALATION & TRACKING AGENT
================================================
Maintain append-only case timelines, SLA status, and escalation counters.

Timeline states (Member 3 contract):
Case Created → Draft Generated → Submitted → Pending → Reminder Sent → Escalated → Resolved

Also maps onto shared CitizenCaseStatus / UndertrialCaseStatus for CaseState.tracking_status.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple, Union

from app.agents.member3.db.repository import Member3Repository, repository
from app.agents.member3.schemas import (
    CaseActionPayload,
    TimelineState,
    TrackingSnapshot,
    UpdateStateRequest,
)
from app.agents.member3.utils import case_state_to_action_payload
from app.core.constants import AGENT_ESCALATION_TRACKING
from app.core.enums import AgentStatus, CitizenCaseStatus, UndertrialCaseStatus, WorkflowType
from app.schemas.agent_result import AgentResult
from app.schemas.case_state import CaseState, TimelineEvent


_CITIZEN_STATE_MAP = {
    TimelineState.CASE_CREATED.value: CitizenCaseStatus.CASE_CREATED.value,
    TimelineState.DRAFT_GENERATED.value: CitizenCaseStatus.DRAFT_PREPARED.value,
    TimelineState.SUBMITTED.value: CitizenCaseStatus.SUBMITTED.value,
    TimelineState.PENDING.value: CitizenCaseStatus.WAITING.value,
    TimelineState.REMINDER_SENT.value: CitizenCaseStatus.FOLLOW_UP_DUE.value,
    TimelineState.ESCALATED.value: CitizenCaseStatus.ESCALATION_RECOMMENDED.value,
    TimelineState.RESOLVED.value: CitizenCaseStatus.RESOLVED.value,
}

_UNDERTRIAL_STATE_MAP = {
    TimelineState.CASE_CREATED.value: UndertrialCaseStatus.CASE_CREATED.value,
    TimelineState.DRAFT_GENERATED.value: UndertrialCaseStatus.APPLICATION_PREPARED.value,
    TimelineState.SUBMITTED.value: UndertrialCaseStatus.LEGAL_AID_ROUTED.value,
    TimelineState.PENDING.value: UndertrialCaseStatus.ADVOCATE_REVIEW.value,
    TimelineState.REMINDER_SENT.value: UndertrialCaseStatus.NEXT_ACTION.value,
    TimelineState.ESCALATED.value: UndertrialCaseStatus.LEGAL_REVIEW.value,
    TimelineState.RESOLVED.value: UndertrialCaseStatus.ORDER.value,
}


class EscalationTrackingAgent:
    """Agent 8: Escalation & Tracking."""

    def __init__(self, repo: Optional[Member3Repository] = None):
        self.agent_name = AGENT_ESCALATION_TRACKING
        self.repo = repo or repository

    async def update_state(self, request: UpdateStateRequest, case_type: Optional[str] = None) -> TrackingSnapshot:
        return self.repo.append_timeline(
            case_id=request.case_id,
            state=request.state,
            actor=request.actor,
            notes=request.notes,
            case_type=case_type,
            next_deadline=request.next_deadline,
        )

    async def get_tracking(self, case_id: str) -> TrackingSnapshot:
        return self.repo.get_tracking(case_id)

    async def initialise_from_payload(self, payload: CaseActionPayload) -> TrackingSnapshot:
        """Seed timeline after Agent 5/6: Case Created → Draft Generated (if drafts present)."""
        snap = await self.update_state(
            UpdateStateRequest(
                case_id=payload.case_id,
                state=TimelineState.CASE_CREATED.value,
                actor="agent_8",
                notes="Case entered Action & Communication layer",
            ),
            case_type=payload.case_type.value,
        )
        if payload.draft_documents:
            snap = await self.update_state(
                UpdateStateRequest(
                    case_id=payload.case_id,
                    state=TimelineState.DRAFT_GENERATED.value,
                    actor="agent_8",
                    notes=f"{len(payload.draft_documents)} draft(s) available for review",
                ),
                case_type=payload.case_type.value,
            )
        return snap

    async def process(self, case_state: Union[CaseState, Dict[str, Any]]) -> Tuple[AgentResult, CaseState]:
        if isinstance(case_state, dict):
            state = CaseState.model_validate(case_state)
        else:
            state = case_state

        updated_state = state.model_copy(deep=True)
        payload = CaseActionPayload.model_validate(case_state_to_action_payload(updated_state))
        snap = await self.initialise_from_payload(payload)

        # Align shared CaseState timeline + tracking_status
        timeline: List[TimelineEvent] = list(updated_state.timeline_events or [])
        for entry in snap.timeline:
            timeline.append(
                TimelineEvent(
                    event_type="STATE_CHANGE" if "Reminder" not in entry.state and "Escalat" not in entry.state else "FOLLOW_UP",
                    event_title=entry.state,
                    event_description=entry.notes or entry.state,
                    event_date=entry.timestamp,
                    is_deadline=entry.state in {
                        TimelineState.REMINDER_SENT.value,
                        TimelineState.ESCALATED.value,
                    },
                    is_completed=entry.state == TimelineState.RESOLVED.value,
                )
            )

        # Ensure a follow-up deadline event exists
        if snap.next_deadline:
            timeline.append(
                TimelineEvent(
                    event_type="FOLLOW_UP_DEADLINE",
                    event_title="SLA follow-up deadline",
                    event_description=(
                        f"Auto-reminder/escalation window based on case type "
                        f"'{payload.case_type.value}' SLA."
                    ),
                    event_date=snap.next_deadline,
                    is_deadline=True,
                    is_completed=False,
                )
            )

        if updated_state.workflow_type == WorkflowType.UNDERTRIAL:
            status = _UNDERTRIAL_STATE_MAP.get(
                snap.current_state or "",
                UndertrialCaseStatus.LEGAL_AID_ROUTED.value,
            )
        else:
            status = _CITIZEN_STATE_MAP.get(
                snap.current_state or "",
                CitizenCaseStatus.DRAFT_PREPARED.value,
            )

        updated_state.tracking_status = status
        updated_state.timeline_events = timeline

        result = AgentResult(
            agent_name=self.agent_name,
            case_id=updated_state.case_id,
            status=AgentStatus.SUCCESS,
            data={
                "tracking": snap.model_dump(),
                "tracking_status": status,
                "timeline_events_count": len(timeline),
            },
            explanation=(
                f"Tracking initialised. Current state='{snap.current_state}', "
                f"SLA={snap.sla_status.value}, escalation_count={snap.escalation_count}."
            ),
            human_review_required=False,
        )
        return result, updated_state
