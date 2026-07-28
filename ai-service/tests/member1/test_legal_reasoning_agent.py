"""
Unit Tests for Agent 2 — Legal Reasoning & Case Verification Agent
==================================================================
Location: ai-service/tests/member1/test_legal_reasoning_agent.py
"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from app.agents.member1.legal_reasoning_verification_agent import (
    LegalReasoningVerificationAgent,
    LegalReasoningVerificationAgentError
)
from app.agents.member1.intake_agent import IntakeAgent
from app.core.enums import CaseCategory, WorkflowType, AgentStatus
from app.schemas.case_state import CaseState
from app.schemas.verification_schemas import CitizenReasoningResult
from app.services.gemini_service import GeminiService, GeminiError
from app.services.case_data_service import CaseDataService, CaseDataServiceError
from app.providers.case_data.mock_provider import MockCaseDataProvider


# ============================================================
# Test 1: Citizen Rental Dispute (Mocked Gemini)
# ============================================================
@pytest.mark.asyncio
async def test_citizen_rental_dispute():
    mock_gemini = MagicMock(spec=GeminiService)
    mock_gemini.is_configured.return_value = True
    
    mock_gemini.generate_legal_reasoning = AsyncMock(
        return_value=CitizenReasoningResult(
            legal_issue="Security Deposit Dispute",
            case_category="RENTAL_DISPUTE",
            relevant_facts=["Security deposit amount of 20000", "Vacation date of 2026-06-10"],
            missing_information=["Rental agreement copy", "Proof of delivery of vacant possession"],
            possible_routes=["Serve legal notice to landlord", "File grievance under Rent Control Act Section 30"],
            explanation="The landlord is legally required to refund the security deposit upon receiving vacant possession of the premises.",
            source_references=["Model Tenancy Act, 2021 Section 21 & Section 22"],
            human_review_required=False
        )
    )

    agent = LegalReasoningVerificationAgent(gemini_service=mock_gemini)
    case_state = CaseState(
        workflow_type=WorkflowType.CITIZEN,
        case_category=CaseCategory.RENTAL_DISPUTE,
        problem_description="My landlord has not returned my security deposit.",
        extracted_facts={"amount": 20000.0, "important_dates": {"vacated_date": "2026-06-10"}}
    )

    result, updated_state = await agent.process(case_state)

    assert result.status == AgentStatus.SUCCESS
    assert updated_state.workflow_type == WorkflowType.CITIZEN
    assert updated_state.case_category == CaseCategory.RENTAL_DISPUTE
    assert "Security Deposit Dispute" in updated_state.verified_facts["legal_issue"]
    assert len(updated_state.legal_sources) == 1
    assert updated_state.legal_sources[0].source_name == "Model Tenancy Act, 2021"


# ============================================================
# Test 2: Citizen Salary Grievance (Mocked Gemini)
# ============================================================
@pytest.mark.asyncio
async def test_citizen_salary_grievance():
    mock_gemini = MagicMock(spec=GeminiService)
    mock_gemini.is_configured.return_value = True
    
    mock_gemini.generate_legal_reasoning = AsyncMock(
        return_value=CitizenReasoningResult(
            legal_issue="Non-Payment of Wages",
            case_category="SALARY_PF_GRIEVANCE",
            relevant_facts=["Salary non-payment"],
            missing_information=["Employment contract", "Payslips"],
            possible_routes=["File claim under Payment of Wages Act Section 15"],
            explanation="The Payment of Wages Act requires employers to pay wages within specified timelines.",
            source_references=["Payment of Wages Act, 1936 Section 5 & Section 15"],
            human_review_required=False
        )
    )

    agent = LegalReasoningVerificationAgent(gemini_service=mock_gemini)
    case_state = CaseState(
        workflow_type=WorkflowType.CITIZEN,
        case_category=CaseCategory.SALARY_PF_GRIEVANCE,
        problem_description="My employer has not paid my salary."
    )

    result, updated_state = await agent.process(case_state)

    assert result.status == AgentStatus.SUCCESS
    assert "Non-Payment of Wages" in updated_state.verified_facts["legal_issue"]
    assert updated_state.legal_sources[0].source_name == "Payment of Wages Act, 1936"


# ============================================================
# Test 3: Unknown Citizen Issue (Returns Insufficient/Safe Error)
# ============================================================
@pytest.mark.asyncio
async def test_unknown_citizen_issue():
    agent = LegalReasoningVerificationAgent()
    case_state = CaseState(
        workflow_type=WorkflowType.CITIZEN,
        case_category=CaseCategory.UNKNOWN,
        problem_description="Some completely vague problem description."
    )

    result, updated_state = await agent.process(case_state)

    assert result.status == AgentStatus.FAILED
    assert "INSUFFICIENT_VERIFIED_LEGAL_INFORMATION" in result.errors


# ============================================================
# Test 4: Matching CNR Mock Case
# ============================================================
@pytest.mark.asyncio
async def test_matching_cnr_mock_case():
    agent = LegalReasoningVerificationAgent()
    case_state = CaseState(
        workflow_type=WorkflowType.UNDERTRIAL,
        cnr="MHAH010012342023",
        fir_number="FIR-102/2023",
        court="District & Sessions Court, Pune",
        district="Pune",
        acts_sections=["IPC Section 379", "IPC Section 411"]
    )

    result, updated_state = await agent.process(case_state)

    assert result.status == AgentStatus.SUCCESS
    assert updated_state.verified_facts["cnr"] == "MHAH010012342023"
    assert len(updated_state.discrepancies) == 0
    assert result.data["provider"] == "MOCK"


# ============================================================
# Test 5: FIR Mismatch Detection
# ============================================================
@pytest.mark.asyncio
async def test_fir_mismatch_detection():
    agent = LegalReasoningVerificationAgent()
    # User provides FIR-123/2026, provider has FIR-102/2023
    case_state = CaseState(
        workflow_type=WorkflowType.UNDERTRIAL,
        cnr="MHAH010012342023",
        fir_number="FIR-123/2026",
        court="District & Sessions Court, Pune",
        district="Pune",
        acts_sections=["IPC Section 379", "IPC Section 411"]
    )

    result, updated_state = await agent.process(case_state)

    assert result.status == AgentStatus.HUMAN_REVIEW_REQUIRED
    assert updated_state.human_review_required is True
    assert len(updated_state.discrepancies) == 1
    assert "fir_number mismatch" in updated_state.discrepancies[0]
    # Check user value and provider value are preserved in data
    discrepancy = result.data["discrepancies"][0]
    assert discrepancy["provided_value"] == "FIR-123/2026"
    assert discrepancy["provider_value"] == "FIR-102/2023"


# ============================================================
# Test 6: Unknown CNR Handling
# ============================================================
@pytest.mark.asyncio
async def test_unknown_cnr():
    agent = LegalReasoningVerificationAgent()
    case_state = CaseState(
        workflow_type=WorkflowType.UNDERTRIAL,
        cnr="MHPN010012342099"  # Fictional unknown CNR
    )

    result, updated_state = await agent.process(case_state)

    assert result.status == AgentStatus.FAILED
    assert "CASE_NOT_FOUND_IN_CONFIGURED_PROVIDER" in result.errors


# ============================================================
# Test 7: Missing CNR
# ============================================================
@pytest.mark.asyncio
async def test_missing_cnr():
    agent = LegalReasoningVerificationAgent()
    case_state = CaseState(
        workflow_type=WorkflowType.UNDERTRIAL,
        cnr=None
    )

    result, updated_state = await agent.process(case_state)

    assert result.status == AgentStatus.FAILED
    assert "MORE_INFORMATION_REQUIRED" in result.errors


# ============================================================
# Test 8: Safety Test (No Bail / Guilt Decision)
# ============================================================
@pytest.mark.asyncio
async def test_safety_boundaries():
    agent = LegalReasoningVerificationAgent()
    case_state = CaseState(
        workflow_type=WorkflowType.UNDERTRIAL,
        cnr="MHAH010012342023"
    )

    result, updated_state = await agent.process(case_state)
    explanation = result.explanation.upper()

    safety_violations = ["BAIL_GRANTED", "BAIL_DENIED", "BAIL_ELIGIBLE", "GUILTY", "NOT_GUILTY", "BAIL CHANCE"]
    for violation in safety_violations:
        assert violation not in explanation


# ============================================================
# Test 9: Gemini Hallucination Test
# ============================================================
@pytest.mark.asyncio
async def test_gemini_hallucination_prevention():
    mock_gemini = MagicMock(spec=GeminiService)
    mock_gemini.is_configured.return_value = True
    
    # Return structured reasoning with strict facts, asserting no invented details
    mock_gemini.generate_legal_reasoning = AsyncMock(
        return_value=CitizenReasoningResult(
            legal_issue="Non-Payment of Wages",
            case_category="SALARY_PF_GRIEVANCE",
            relevant_facts=["Salary non-payment"],
            missing_information=["Payslips", "Employment contract"],
            possible_routes=["File complaint under Section 15 of Payment of Wages Act"],
            explanation="The user reported non-payment of salary. No specific salary amount or employer name was provided in the input.",
            source_references=["Payment of Wages Act, 1936"],
            human_review_required=False
        )
    )

    agent = LegalReasoningVerificationAgent(gemini_service=mock_gemini)
    case_state = CaseState(
        workflow_type=WorkflowType.CITIZEN,
        case_category=CaseCategory.SALARY_PF_GRIEVANCE,
        problem_description="My employer has not paid my salary."
    )

    result, updated_state = await agent.process(case_state)
    explanation = result.explanation.lower()

    # Assert no hallucinated placeholders or details are present
    assert "₹" not in explanation
    assert "rs." not in explanation
    assert "xyz" not in explanation
    assert "abc" not in explanation


# ============================================================
# Test 10: Mock Provider Test
# ============================================================
@pytest.mark.asyncio
async def test_mock_case_provider():
    provider = MockCaseDataProvider()
    record = await provider.get_case_by_cnr("MHAH010012342023")
    assert record is not None
    assert record["court"] == "District & Sessions Court, Pune"
    assert record["custody_information"]["in_custody"] is True

    record_not_found = await provider.get_case_by_cnr("INVALID_CNR_123")
    # For MockCaseDataProvider, unknown CNRs generate a structured synthetic case
    assert record_not_found is not None
    assert record_not_found["cnr"] == "INVALID_CNR_123"
