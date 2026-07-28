"""
Tests for Member 1 Orchestrator and High-Level Workflows
==========================================================
Location: ai-service/tests/member1/test_member1_orchestrator.py
"""

import pytest
from unittest.mock import MagicMock, AsyncMock

from app.orchestrator.member1_orchestrator import Member1Orchestrator
from app.schemas.member1_schemas import Member1ProcessRequest
from app.core.enums import Member1WorkflowState, WorkflowType, InputType
from app.schemas.intake_schemas import IntakeExtractionResult
from app.core.constants import AGENT_INTAKE, AGENT_LEGAL_REASONING, AGENT_RISK_ELIGIBILITY
from app.core.config import settings


@pytest.mark.asyncio
async def test_orchestrator_citizen_e2e_flow():
    """Test automated E2E workflow for Citizen Rental Dispute."""
    orchestrator = Member1Orchestrator()
    
    # Mock Agent 1 intake for Citizen
    orchestrator.intake_agent.gemini_service.extract_structured_intake = AsyncMock(
        return_value=IntakeExtractionResult(
            workflow_type=WorkflowType.CITIZEN,
            case_category="RENTAL_DISPUTE",
            problem_description="Landlord withholding 20000 deposit.",
            amount=20000.0,
            important_dates=[],
            custody_facts=[],
            extracted_facts=[],
            missing_information=["rental_agreement_copy"],
            language_detected="en"
        )
    )

    req = Member1ProcessRequest(
        text="My landlord in Pune has not returned my ₹20,000 security deposit.",
        input_type=InputType.TEXT
    )

    result = await orchestrator.process_workflow(req)

    assert result.workflow_type == WorkflowType.CITIZEN
    assert result.current_state in (Member1WorkflowState.MEMBER1_COMPLETE, Member1WorkflowState.HUMAN_REVIEW_REQUIRED)
    assert len(result.agent_results) == 3
    assert result.completed_agents == [
        AGENT_INTAKE,
        AGENT_LEGAL_REASONING,
        AGENT_RISK_ELIGIBILITY
    ]


@pytest.mark.asyncio
async def test_orchestrator_undertrial_mock_flow():
    """Test automated E2E workflow for Undertrial prisoner using Mock provider."""
    orchestrator = Member1Orchestrator()
    
    orchestrator.intake_agent.gemini_service.extract_structured_intake = AsyncMock(
        return_value=IntakeExtractionResult(
            workflow_type=WorkflowType.UNDERTRIAL,
            case_category="UNDERTRIAL_SUPPORT",
            problem_description="Intake for undertrial prisoner.",
            cnr="MHAH010012342023",
            fir_number="FIR-102/2023",
            court="District & Sessions Court, Pune",
            district="Pune",
            acts_sections=["IPC 379"],
            custody_facts=[],
            extracted_facts=[],
            missing_information=[],
            language_detected="en"
        )
    )

    req = Member1ProcessRequest(
        text="Intake for undertrial prisoner: CNR MHAH010012342023, FIR 102/2023.",
        user_cnr="MHAH010012342023"
    )

    result = await orchestrator.process_workflow(req)

    assert result.workflow_type == WorkflowType.UNDERTRIAL
    assert len(result.agent_results) == 3
    assert result.case_state.cnr == "MHAH010012342023"


@pytest.mark.asyncio
async def test_orchestrator_ecourts_assisted_pause_and_resume():
    """Test workflow pause on eCourts CAPTCHA human action requirement and resumption."""
    orchestrator = Member1Orchestrator()
    
    # Configure user-assisted provider
    from app.providers.case_data.user_assisted_provider import ECourtsUserAssistedProvider
    orchestrator.legal_reasoning_agent.case_data_service.provider = ECourtsUserAssistedProvider()

    orchestrator.intake_agent.gemini_service.extract_structured_intake = AsyncMock(
        return_value=IntakeExtractionResult(
            workflow_type=WorkflowType.UNDERTRIAL,
            case_category="UNDERTRIAL_SUPPORT",
            problem_description="Undertrial prisoner case.",
            cnr="MHAH010012342023",
            fir_number="102/2023",
            district="Pune",
            court="Pune Court",
            acts_sections=["IPC 379"],
            custody_facts=[],
            extracted_facts=[],
            missing_information=[],
            language_detected="en"
        )
    )

    req = Member1ProcessRequest(
        text="Bail review for CNR MHAH010012342023.",
        user_cnr="MHAH010012342023"
    )

    # 1. Process workflow -> should pause
    result = await orchestrator.process_workflow(req)

    assert result.current_state == Member1WorkflowState.ECOURTS_HUMAN_ACTION_REQUIRED
    assert result.human_action_required is True

    # 2. Resume workflow with imported official record -> should complete
    resume_result = await orchestrator.resume_workflow(
        workflow_id=result.workflow_id,
        imported_official_record={
            "fir_number": "102/2023",
            "court": "Pune Court",
            "district": "Pune",
            "case_status": "PENDING"
        }
    )

    assert resume_result.current_state in (Member1WorkflowState.MEMBER1_COMPLETE, Member1WorkflowState.HUMAN_REVIEW_REQUIRED)
    assert AGENT_RISK_ELIGIBILITY in resume_result.completed_agents
