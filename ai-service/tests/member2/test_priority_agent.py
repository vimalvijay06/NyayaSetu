"""
Unit tests for Agent 5 — Priority & Action Intelligence Agent.
"""

import asyncio
import pytest
from fastapi.testclient import TestClient

from app.core.enums import AgentStatus, CaseCategory, CaseReadiness, PriorityLevel, WorkflowType
from app.main import app
from app.schemas.case_state import CaseState, DocumentInfo
from app.agents.member2.priority_action_agent import PriorityActionAgent


@pytest.mark.asyncio
async def test_high_priority_domestic_violence():
    """Domestic violence case evaluates to HIGH priority with escalation and legal aid."""
    agent = PriorityActionAgent()
    state = CaseState(
        workflow_type=WorkflowType.CITIZEN,
        case_category=CaseCategory.OTHER,
        problem_description="Domestic violence in my household, urgent safety risk.",
    )
    result, updated = await agent.process(state)

    assert result.status == AgentStatus.SUCCESS
    assert updated.priority_level == PriorityLevel.HIGH
    assert updated.escalation_required is True
    assert updated.legal_aid_required is True
    assert "urgent" in updated.next_step.lower() or "emergency" in updated.next_step.lower() or "aid" in updated.next_step.lower()
    print("DV High Priority test passed.")


@pytest.mark.asyncio
async def test_medium_priority_consumer():
    """Consumer dispute evaluates to MEDIUM priority with missing documents."""
    agent = PriorityActionAgent()
    state = CaseState(
        workflow_type=WorkflowType.CITIZEN,
        case_category=CaseCategory.CONSUMER_DISPUTE,
        problem_description="Seller refused refund for bad laptop.",
        verified_facts={"issue": "defective laptop"}
    )
    result, updated = await agent.process(state)

    assert result.status == AgentStatus.SUCCESS
    assert updated.priority_level == PriorityLevel.MEDIUM
    assert updated.case_readiness == CaseReadiness.PARTIALLY_READY
    assert "Invoice" in updated.missing_documents
    print("Consumer Medium Priority test passed.")


@pytest.mark.asyncio
async def test_low_priority_agreement():
    """Agreement review evaluates to LOW priority and is ready if documents exist."""
    agent = PriorityActionAgent()
    state = CaseState(
        workflow_type=WorkflowType.CITIZEN,
        case_category=CaseCategory.AGREEMENT_REVIEW,
        problem_description="Review standard freelance agreement.",
        documents=[DocumentInfo(document_id="doc123", file_name="contract.pdf", document_type="PDF")]
    )
    result, updated = await agent.process(state)

    assert result.status == AgentStatus.SUCCESS
    assert updated.priority_level == PriorityLevel.LOW
    assert updated.case_readiness == CaseReadiness.READY
    print("Agreement Low Priority test passed.")


@pytest.mark.asyncio
async def test_undertrial_bail():
    """Undertrial review with bail request evaluates to HIGH priority and legal aid required."""
    agent = PriorityActionAgent()
    state = CaseState(
        workflow_type=WorkflowType.UNDERTRIAL,
        case_category=CaseCategory.UNDERTRIAL_SUPPORT,
        problem_description="Apply for bail review hearing.",
        cnr="MHAH010012342023",
        fir_number="12/2023"
    )
    result, updated = await agent.process(state)

    assert result.status == AgentStatus.SUCCESS
    assert updated.priority_level == PriorityLevel.HIGH
    assert updated.legal_aid_required is True
    print("Undertrial bail test passed.")


def test_priority_api_endpoint():
    """POST /api/priority evaluates and returns updated case state."""
    client = TestClient(app)
    payload = {
        "case_state": {
            "workflow_type": "CITIZEN",
            "case_category": "RENTAL_DISPUTE",
            "problem_description": "Landlord locking tenant out.",
            "verified_facts": {"classified_issue": "RENTAL_DISPUTE"}
        }
    }

    response = client.post("/api/priority", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["agent_result"]["agent_name"] == "priority_action_agent"
    assert body["updated_case_state"]["priority_level"] == "MEDIUM"
    assert "Rental Agreement" in body["updated_case_state"]["missing_documents"]
    print("Priority API endpoint test passed.")


def test_invalid_request_api_endpoint():
    """POST /api/priority handles missing payload validation."""
    client = TestClient(app)
    response = client.post("/api/priority", json={})
    assert response.status_code == 422
    print("Invalid request API endpoint test passed.")


async def run_all_tests():
    await test_high_priority_domestic_violence()
    await test_medium_priority_consumer()
    await test_low_priority_agreement()
    await test_undertrial_bail()
    test_priority_api_endpoint()
    test_invalid_request_api_endpoint()
    print("All Agent 5 tests passed.")


if __name__ == "__main__":
    asyncio.run(run_all_tests())
