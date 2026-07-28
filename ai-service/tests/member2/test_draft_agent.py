"""
Unit tests for Agent 6 — Smart Auto-Draft Agent.
"""

import pytest
from fastapi.testclient import TestClient

from app.core.enums import AgentStatus, CaseCategory, DraftType, WorkflowType
from app.main import app
from app.schemas.case_state import CaseState, DocumentInfo, LegalSource, Precedent
from app.agents.member2.smart_auto_draft_agent import SmartAutoDraftAgent


@pytest.mark.asyncio
async def test_consumer_complaint_draft():
    """Agent generates a Consumer Complaint draft correctly."""
    agent = SmartAutoDraftAgent()
    state = CaseState(
        workflow_type=WorkflowType.CITIZEN,
        case_category=CaseCategory.CONSUMER_DISPUTE,
        problem_description="Seller sent a broken TV and refused replacement.",
        verified_facts={"defect": "Broken TV"},
        legal_sources=[LegalSource(document_title="Consumer Protection Act, 2019")],
        precedents=[Precedent(case_title="Sharma v. Electronics Ltd.", court="NCDRC")],
        recommended_actions=["File formal complaint with District Forum."],
        missing_documents=["Invoice", "Warranty Card"]
    )
    result, updated = await agent.process(state)

    assert result.status == AgentStatus.SUCCESS
    assert len(updated.drafts) == 1
    draft = updated.drafts[0]
    assert draft.draft_type == DraftType.CONSUMER_COMPLAINT.value
    assert "Consumer Complaint" in draft.title
    assert "broken TV" in draft.content
    assert "[Upload Invoice]" in draft.content
    assert "[Upload Warranty Card]" in draft.content
    assert "Consumer Protection Act" in draft.content
    assert "Sharma v. Electronics" in draft.content
    assert draft.is_reviewed is False
    assert "AI-assisted" in draft.disclaimer


@pytest.mark.asyncio
async def test_undertrial_bail_brief():
    """Agent generates a Bail Application brief correctly."""
    agent = SmartAutoDraftAgent()
    state = CaseState(
        workflow_type=WorkflowType.UNDERTRIAL,
        case_category=CaseCategory.UNDERTRIAL_SUPPORT,
        case_type="Bail Application",
        problem_description="Applying for bail under Section 437.",
        verified_facts={"custody": 120},
        missing_documents=["FIR", "Charge Sheet"]
    )
    result, updated = await agent.process(state)

    assert result.status == AgentStatus.SUCCESS
    assert len(updated.drafts) == 1
    draft = updated.drafts[0]
    assert draft.draft_type == DraftType.DRAFT_APPLICATION.value
    assert "[Attach FIR]" in draft.content
    assert "[Attach Charge Sheet]" in draft.content


@pytest.mark.asyncio
async def test_validation_failure():
    """Agent fails gracefully when no problem description or facts are present."""
    agent = SmartAutoDraftAgent()
    state = CaseState(
        workflow_type=WorkflowType.CITIZEN,
        case_category=CaseCategory.RENTAL_DISPUTE
    )
    result, updated = await agent.process(state)

    assert result.status == AgentStatus.FAILED
    assert result.errors
    assert "Missing facts" in result.explanation


def test_draft_api_endpoint():
    """POST /api/draft evaluates and returns updated case state."""
    client = TestClient(app)
    payload = {
        "case_state": {
            "workflow_type": "CITIZEN",
            "case_category": "RTI_ASSISTANCE",
            "problem_description": "Public Information Officer denied details on local road construction.",
            "verified_facts": {"issue": "RTI Denied"},
            "missing_information": ["PIO Name and Address"]
        }
    }

    response = client.post("/api/draft", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["agent_result"]["agent_name"] == "auto_draft_agent"
    
    drafts = body["updated_case_state"]["drafts"]
    assert len(drafts) == 1
    assert drafts[0]["draft_type"] == "RTI_DRAFT"
    assert "[Provide PIO Name and Address]" in drafts[0]["content"]
    assert drafts[0]["is_reviewed"] is False


def test_invalid_request_api_endpoint():
    """POST /api/draft handles missing payload validation."""
    client = TestClient(app)
    response = client.post("/api/draft", json={})
    assert response.status_code == 422
