"""
Unit tests for Agent 4 — Legal Research & Precedent Agent.
"""

import asyncio
import pytest
from pathlib import Path

from fastapi.testclient import TestClient

from app.agents.member2.legal_research_agent import (
    NO_VERIFIED_SOURCE_FOUND,
    LegalResearchAgent,
)
from app.core.enums import AgentStatus, CaseCategory, WorkflowType
from app.main import app
from app.schemas.case_state import CaseState
from app.services.legal_rag_service import LegalRAGService
from app.services.knowledge_loader import KnowledgeLoader


@pytest.mark.asyncio
async def test_citizen_rental_case():
    """Citizen workflow retrieves rental law and precedent sources."""
    agent = LegalResearchAgent()
    state = CaseState(
        workflow_type=WorkflowType.CITIZEN,
        case_category=CaseCategory.RENTAL_DISPUTE,
        problem_description=(
            "Landlord refuses to return security deposit after tenant vacated."
        ),
        verified_facts={"classified_issue": "RENTAL_DISPUTE"},
    )

    result, updated = await agent.process(state)

    assert result.status == AgentStatus.SUCCESS
    assert updated.legal_sources
    assert len(updated.legal_sources) >= 1
    assert updated.precedents
    assert result.data["confidence"] in {"HIGH", "MEDIUM", "LOW"}
    assert result.data["summary"] != NO_VERIFIED_SOURCE_FOUND
    assert result.data["sources_count"] >= 1
    print("Citizen rental case test passed.")


@pytest.mark.asyncio
async def test_undertrial_bail_case():
    """Undertrial workflow retrieves criminal law and bail precedents."""
    agent = LegalResearchAgent()
    state = CaseState(
        workflow_type=WorkflowType.UNDERTRIAL,
        cnr="MHAH010012342023",
        court="District & Sessions Court, Pune",
        case_type="Bail Review",
        acts_sections=["CrPC Section 437"],
        verified_facts={
            "custody_information": {"custody_duration_days": 120},
            "case_status": "Pending bail hearing",
        },
    )

    result, updated = await agent.process(state)

    assert result.status == AgentStatus.SUCCESS
    assert updated.legal_sources
    assert updated.precedents
    assert any(
        "bail" in (precedent.case_title or "").lower()
        or "bail" in (precedent.summary or "").lower()
        or "undertrial" in (precedent.summary or "").lower()
        for precedent in updated.precedents
    )
    print("Undertrial bail case test passed.")


@pytest.mark.asyncio
async def test_unknown_case():
    """Unknown category retrieves general consumer/rent sources based on text."""
    agent = LegalResearchAgent()
    state = CaseState(
        workflow_type=WorkflowType.CITIZEN,
        case_category=CaseCategory.UNKNOWN,
        problem_description="Dispute over money and property.",
    )
    result, updated = await agent.process(state)
    assert result.status in {AgentStatus.SUCCESS, AgentStatus.PARTIAL}
    print("Unknown case test passed.")


@pytest.mark.asyncio
async def test_no_source_found():
    """Unrelated query with empty knowledge base returns no verified sources."""
    empty_kb = Path(__file__).resolve().parents[2] / "app" / "knowledge" / "empty_test"
    empty_kb.mkdir(exist_ok=True)
    loader = KnowledgeLoader(knowledge_base_path=empty_kb)
    rag_service = LegalRAGService(knowledge_loader=loader)
    agent = LegalResearchAgent(rag_service=rag_service)

    state = CaseState(
        workflow_type=WorkflowType.CITIZEN,
        case_category=CaseCategory.OTHER,
        problem_description="Obscure unrelated topic with no legal mapping xyz123.",
    )

    result, updated = await agent.process(state)

    assert result.status == AgentStatus.PARTIAL
    assert result.data["summary"] == NO_VERIFIED_SOURCE_FOUND
    assert result.human_review_required is True
    assert "statutory_provisions" in result.data["missing_sources"]
    assert updated.legal_sources is None
    assert updated.precedents is None
    print("No source found test passed.")


@pytest.mark.asyncio
async def test_multiple_source_retrieval():
    """Consumer dispute retrieves multiple verified sources."""
    agent = LegalResearchAgent()
    state = CaseState(
        workflow_type=WorkflowType.CITIZEN,
        case_category=CaseCategory.CONSUMER_DISPUTE,
        problem_description=(
            "Seller delivered defective refrigerator and refuses refund or replacement."
        ),
        verified_facts={"classified_issue": "CONSUMER_DISPUTE"},
    )

    result, updated = await agent.process(state)

    assert result.status == AgentStatus.SUCCESS
    assert result.data["sources_count"] >= 1
    assert len(updated.legal_sources or []) + len(updated.precedents or []) >= 2
    assert result.data["confidence"] in {"HIGH", "MEDIUM"}
    print("Multiple source retrieval test passed.")


def test_json_loading():
    """Knowledge Loader properly parses JSON files."""
    loader = KnowledgeLoader()
    docs = loader.load_documents()
    assert len(docs) > 0
    law_docs = [d for d in docs if d.doc_type == "law"]
    assert len(law_docs) > 0
    print("JSON loading test passed.")


def test_research_api_endpoint():
    """POST /api/research returns research result for a citizen case."""
    client = TestClient(app)
    payload = {
        "case_state": {
            "workflow_type": "CITIZEN",
            "case_category": "RTI_ASSISTANCE",
            "problem_description": "Public authority denied RTI information request.",
            "verified_facts": {"classified_issue": "RTI_ASSISTANCE"},
        }
    }

    response = client.post("/api/research", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["agent_result"]["agent_name"] == "legal_research_agent"
    assert body["agent_result"]["data"]["summary"]
    assert "legal_sources" in body["agent_result"]["data"]
    assert "precedents" in body["agent_result"]["data"]
    assert "confidence" in body["agent_result"]["data"]
    print("Research API endpoint test passed.")


def test_invalid_request_api_endpoint():
    """POST /api/research handles missing payload properly."""
    client = TestClient(app)
    response = client.post("/api/research", json={})
    assert response.status_code == 422  # FastAPI validation error
    print("Invalid request API endpoint test passed.")


async def run_all_tests():
    await test_citizen_rental_case()
    await test_undertrial_bail_case()
    await test_unknown_case()
    await test_no_source_found()
    await test_multiple_source_retrieval()
    test_json_loading()
    test_research_api_endpoint()
    test_invalid_request_api_endpoint()
    print("All Agent 4 tests passed.")


if __name__ == "__main__":
    asyncio.run(run_all_tests())
