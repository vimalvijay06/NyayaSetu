"""Tests for Agent 8 — Escalation & Tracking."""

from datetime import datetime, timedelta

import pytest

from app.agents.member3.db.repository import Member3Repository
from app.agents.member3.escalation_tracking_agent import EscalationTrackingAgent
from app.agents.member3.scheduler.jobs import scan_sla_and_notify
from app.agents.member3.schemas import (
    CaseActionPayload,
    CaseType,
    TimelineState,
    UpdateStateRequest,
)
from app.core.enums import CaseCategory, WorkflowType
from app.schemas.case_state import CaseState, DraftDocument


@pytest.fixture
def repo():
    r = Member3Repository()
    r._use_db = False
    r.reset_memory()
    return r


@pytest.fixture
def agent(repo):
    return EscalationTrackingAgent(repo=repo)


@pytest.mark.asyncio
async def test_timeline_append_and_get(agent):
    snap = await agent.update_state(
        UpdateStateRequest(
            case_id="NS-T-1",
            state=TimelineState.CASE_CREATED.value,
            actor="test",
        ),
        case_type="consumer_complaint",
    )
    assert snap.current_state == TimelineState.CASE_CREATED.value
    assert len(snap.timeline) == 1
    assert snap.next_deadline is not None

    snap2 = await agent.get_tracking("NS-T-1")
    assert len(snap2.timeline) == 1


@pytest.mark.asyncio
async def test_initialise_with_drafts(agent):
    payload = CaseActionPayload(
        case_id="NS-T-2",
        case_type=CaseType.SALARY_ISSUE,
        district="Kallakurichi",
        draft_documents=[{"type": "complaint", "format": "pdf", "url_or_path": "/tmp/a.pdf"}],
    )
    snap = await agent.initialise_from_payload(payload)
    states = [e.state for e in snap.timeline]
    assert TimelineState.CASE_CREATED.value in states
    assert TimelineState.DRAFT_GENERATED.value in states


@pytest.mark.asyncio
async def test_sla_scan_escalates_breached(agent, repo):
    past = datetime.utcnow() - timedelta(days=2)
    await agent.update_state(
        UpdateStateRequest(
            case_id="NS-SLA-1",
            state=TimelineState.PENDING.value,
            actor="test",
            next_deadline=past,
        ),
        case_type="consumer_complaint",
    )
    summary = await scan_sla_and_notify(tracking_agent=agent)
    assert summary["escalated"] >= 1
    snap = await agent.get_tracking("NS-SLA-1")
    assert snap.current_state == TimelineState.ESCALATED.value
    assert snap.escalation_count >= 1


@pytest.mark.asyncio
async def test_process_case_state(agent):
    state = CaseState(
        case_id="NS-T-3",
        workflow_type=WorkflowType.CITIZEN,
        case_category=CaseCategory.RTI_ASSISTANCE,
        district="Chennai",
        drafts=[DraftDocument(draft_type="RTI_DRAFT", title="RTI Appeal")],
    )
    result, updated = await agent.process(state)
    assert result.status == "SUCCESS"
    assert updated.tracking_status
    assert updated.timeline_events
    assert len(updated.timeline_events) >= 2
