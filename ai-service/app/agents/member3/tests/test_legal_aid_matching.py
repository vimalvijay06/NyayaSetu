"""Tests for Agent 7 — Legal Aid Matching."""

import pytest

from app.agents.member3.db.repository import Member3Repository
from app.agents.member3.legal_aid_matching_agent import LegalAidMatchingAgent
from app.agents.member3.schemas import CaseActionPayload, CaseType, Priority, UserType
from app.core.enums import CaseCategory, WorkflowType
from app.schemas.case_state import CaseState


@pytest.fixture
def agent():
    repo = Member3Repository()
    repo._use_db = False
    return LegalAidMatchingAgent(repo=repo)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "case_type,expected_type_substr",
    [
        (CaseType.CONSUMER_COMPLAINT, "consumer"),
        (CaseType.SALARY_ISSUE, "labour"),
        (CaseType.PF_ISSUE, "epfo"),
        (CaseType.RTI, "information"),
        (CaseType.DOMESTIC_ABUSE, "protection"),
        (CaseType.UNDERTRIAL_BAIL, "dlsa"),
        (CaseType.PROPERTY_DISPUTE, "revenue"),
        (CaseType.RENTAL_DISPUTE, "rent"),
        (CaseType.ELDERLY_SUPPORT, "protection"),
        (CaseType.OTHER, "dlsa"),
    ],
)
async def test_match_all_case_types(agent, case_type, expected_type_substr):
    payload = CaseActionPayload(
        case_id="NS-2026-000123",
        case_type=case_type,
        district="Kallakurichi",
        state="Tamil Nadu",
        priority=Priority.HIGH,
    )
    result = await agent.match(payload)
    assert result.case_id == "NS-2026-000123"
    assert expected_type_substr in result.authority.type
    assert result.authority.name
    assert result.recommended_next_step


@pytest.mark.asyncio
async def test_undertrial_forces_dlsa(agent):
    payload = CaseActionPayload(
        case_id="NS-UT-1",
        user_type=UserType.UNDERTRIAL,
        case_type=CaseType.CONSUMER_COMPLAINT,  # should be overridden
        district="Kallakurichi",
        state="Tamil Nadu",
    )
    result = await agent.match(payload)
    assert result.authority.type == "dlsa"
    assert "Legal Services" in result.authority.name


@pytest.mark.asyncio
async def test_unmapped_district_falls_back(agent):
    payload = CaseActionPayload(
        case_id="NS-FB-1",
        case_type=CaseType.CONSUMER_COMPLAINT,
        district="UnknownDistrictXYZ",
        state="Tamil Nadu",
    )
    result = await agent.match(payload)
    assert result.authority.type == "consumer_commission"
    assert result.authority.name  # state-level fallback


@pytest.mark.asyncio
async def test_process_updates_case_state(agent):
    state = CaseState(
        case_id="NS-CS-1",
        workflow_type=WorkflowType.CITIZEN,
        case_category=CaseCategory.CONSUMER_DISPUTE,
        district="Kallakurichi",
        problem_description="Defective phone, refund denied",
    )
    result, updated = await agent.process(state)
    assert result.status == "SUCCESS"
    assert updated.legal_aid_route is not None
    assert "Consumer" in updated.legal_aid_route.organisation_name
    assert "lawyer has officially been appointed" not in (updated.legal_aid_route.notes or "").lower()
