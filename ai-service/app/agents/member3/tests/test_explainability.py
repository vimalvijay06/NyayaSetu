"""Tests for Agent 9 — Explainability & Communication (+ e2e orchestrator)."""

import pytest

from app.agents.member3.action_orchestrator import handle_case_action
from app.agents.member3.db.repository import Member3Repository
from app.agents.member3.explainability_communication_agent import ExplainabilityCommunicationAgent
from app.agents.member3.notifiers.dashboard_notifier import DashboardNotifier
from app.agents.member3.notifiers.sms_notifier import SmsNotifier
from app.agents.member3.schemas import (
    CaseActionPayload,
    CaseType,
    ContactInfo,
    ExplanationOf,
    LanguagePreference,
    NotifyChannel,
    NotifyRequest,
    Priority,
    UserType,
)
from app.core.enums import CaseCategory, PriorityLevel, WorkflowType
from app.schemas.case_state import CaseState, LegalAidRoute
from app.core.enums import LegalAidRouteType


@pytest.fixture
def repo():
    r = Member3Repository()
    r._use_db = False
    r.reset_memory()
    return r


@pytest.fixture
def agent(repo):
    return ExplainabilityCommunicationAgent(
        repo=repo,
        sms=SmsNotifier(),
        dashboard=DashboardNotifier(),
    )


@pytest.mark.asyncio
async def test_english_and_tamil_explanations(agent):
    en = await agent.generate_message(
        NotifyRequest(
            case_id="NS-E-1",
            language=LanguagePreference.EN,
            explanation_of=ExplanationOf.PRIORITY,
            context={"case_id": "NS-E-1", "priority": "high", "priority_reason": "hearing delayed"},
        )
    )
    ta = await agent.generate_message(
        NotifyRequest(
            case_id="NS-E-1",
            language=LanguagePreference.TA,
            explanation_of=ExplanationOf.AUTHORITY_SELECTION,
            context={"case_id": "NS-E-1", "authority_name": "DLSA Kallakurichi"},
        )
    )
    assert "NS-E-1" in en or "high" in en.lower()
    assert "DLSA" in ta or "பரிந்துரை" in ta or "வழக்கு" in ta


@pytest.mark.asyncio
async def test_sms_test_mode(agent):
    result = await agent.notify(
        NotifyRequest(
            case_id="NS-E-2",
            channel=NotifyChannel.SMS,
            language=LanguagePreference.EN,
            message="Test SMS from NyayaSetu",
            recipient="+919876543210",
            explanation_of=ExplanationOf.STATUS,
        )
    )
    assert result.delivery_status.value in {"sent", "delivered", "queued"}
    assert result.message == "Test SMS from NyayaSetu"


@pytest.mark.asyncio
async def test_process_case_state(agent):
    state = CaseState(
        case_id="NS-E-3",
        workflow_type=WorkflowType.CITIZEN,
        case_category=CaseCategory.CONSUMER_DISPUTE,
        district="Kallakurichi",
        language="ta",
        priority=PriorityLevel.HIGH,
        priority_reasons=["Hearing delayed", "Documents complete"],
        legal_aid_route=LegalAidRoute(
            route_type=LegalAidRouteType.CONSUMER_FORUM,
            organisation_name="District Consumer Disputes Redressal Commission, Kallakurichi",
        ),
        tracking_status="DRAFT_PREPARED",
        extracted_facts={"phone": "+919999999999"},
    )
    result, updated = await agent.process(state)
    assert result.status == "SUCCESS"
    assert updated.explanations
    assert updated.notifications
    assert any(n.channel == "SMS" or str(n.channel) == "SMS" for n in updated.notifications)


@pytest.mark.asyncio
async def test_end_to_end_case_action(repo):
    payload = CaseActionPayload(
        case_id="NS-2026-000123",
        user_type=UserType.CITIZEN,
        case_type=CaseType.CONSUMER_COMPLAINT,
        district="Kallakurichi",
        state="Tamil Nadu",
        priority=Priority.HIGH,
        priority_reason="Hearing delayed and documents complete",
        language_preference=LanguagePreference.EN,
        contact=ContactInfo(phone="+919876543210"),
        draft_documents=[{"type": "complaint", "format": "pdf", "url_or_path": "/tmp/c.pdf"}],
    )
    # Use fresh agents bound to same repo
    from app.agents.member3.legal_aid_matching_agent import LegalAidMatchingAgent
    from app.agents.member3.escalation_tracking_agent import EscalationTrackingAgent

    result = await handle_case_action(
        payload,
        legal_aid_agent=LegalAidMatchingAgent(repo=repo),
        tracking_agent=EscalationTrackingAgent(repo=repo),
        communication_agent=ExplainabilityCommunicationAgent(repo=repo),
    )
    assert result.matching.authority.type == "consumer_commission"
    assert len(result.tracking.timeline) >= 1
    assert result.notification.delivery_status.value in {"sent", "delivered", "queued"}
    assert repo.get_tracking("NS-2026-000123").timeline
