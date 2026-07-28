import os
import pytest
from app.agents.member1.risk_eligibility_agent import RiskLegalEligibilityAgent
from app.agents.member1.intake_agent import IntakeAgent
from app.agents.member1.legal_reasoning_verification_agent import LegalReasoningVerificationAgent
from app.schemas.case_state import CaseState
from app.core.enums import WorkflowType, CaseCategory, LegalReviewStatus, AgentStatus


@pytest.mark.asyncio
async def test_bnss_479_case_a_met():
    """Case A: all required information available and screening condition met (first-time offender meeting 1/3 threshold)."""
    agent = RiskLegalEligibilityAgent()
    case_state = CaseState(
        workflow_type=WorkflowType.UNDERTRIAL,
        acts_sections=["IPC Section 379"],
        verified_facts={
            "is_first_time_offender": True,
            "max_imprisonment_days": 1095,  # 3 years
            "custody_information": {
                "custody_duration_days": 400  # > 1/3 (365 days)
            }
        }
    )
    result, updated_state = await agent.process(case_state)
    assert result.status == AgentStatus.SUCCESS
    assert updated_state.eligibility_screening["status"] == "POTENTIALLY_ELIGIBLE_FOR_REVIEW"
    assert "Proviso 1" in updated_state.eligibility_screening["reasons"][0]


@pytest.mark.asyncio
async def test_bnss_479_case_b_not_met():
    """Case B: threshold not met."""
    agent = RiskLegalEligibilityAgent()
    case_state = CaseState(
        workflow_type=WorkflowType.UNDERTRIAL,
        acts_sections=["IPC Section 379"],
        verified_facts={
            "is_first_time_offender": False,
            "max_imprisonment_days": 1095,  # 3 years
            "custody_information": {
                "custody_duration_days": 400  # < 1/2 (547 days)
            }
        }
    )
    result, updated_state = await agent.process(case_state)
    assert result.status == AgentStatus.SUCCESS
    assert updated_state.eligibility_screening["status"] == "NOT_CURRENTLY_FLAGGED"
    assert "does not meet" in updated_state.eligibility_screening["reasons"][0]


@pytest.mark.asyncio
async def test_bnss_479_case_c_missing():
    """Case C: critical information missing."""
    agent = RiskLegalEligibilityAgent()
    case_state = CaseState(
        workflow_type=WorkflowType.UNDERTRIAL,
        verified_facts={
            "is_first_time_offender": True,
            # max_imprisonment_days and acts_sections are missing
            "custody_information": {
                "custody_duration_days": 400
            }
        }
    )
    result, updated_state = await agent.process(case_state)
    assert result.status == AgentStatus.FAILED
    assert updated_state.eligibility_screening["status"] == "INSUFFICIENT_INFORMATION"
    assert "max_imprisonment_days" in result.missing_information
    assert "acts_sections" in result.missing_information


@pytest.mark.asyncio
async def test_bnss_479_case_d_discrepancy():
    """Case D: Agent 2 discrepancy exists."""
    agent = RiskLegalEligibilityAgent()
    case_state = CaseState(
        workflow_type=WorkflowType.UNDERTRIAL,
        discrepancies=["fir_number mismatch: provided '999', retrieved '102'"],
        acts_sections=["IPC Section 379"],
        verified_facts={
            "is_first_time_offender": True,
            "max_imprisonment_days": 1095,
            "custody_information": {
                "custody_duration_days": 400
            }
        }
    )
    result, updated_state = await agent.process(case_state)
    assert result.status == AgentStatus.SUCCESS
    assert updated_state.eligibility_screening["status"] == "HUMAN_REVIEW_REQUIRED"
    assert updated_state.human_review_required is True


@pytest.mark.asyncio
async def test_citizen_timeline_missing():
    """Citizen Test 1: Unclear deposit return timeline."""
    agent = RiskLegalEligibilityAgent()
    case_state = CaseState(
        workflow_type=WorkflowType.CITIZEN,
        case_category=CaseCategory.RENTAL_DISPUTE,
        problem_description="My landlord has not returned my security deposit of 20000 rupees.",
        extracted_facts={"amount": 20000.0}
    )
    result, updated_state = await agent.process(case_state)
    assert result.status == AgentStatus.SUCCESS
    assert len(updated_state.risk_findings) == 1
    finding = updated_state.risk_findings[0]
    assert finding.risk_type == "UNCLEAR_DEPOSIT_RETURN"
    assert "no clear timeline" in finding.description.lower()
    assert "guilty" not in (result.explanation or "").lower()


@pytest.mark.asyncio
async def test_citizen_non_refundable():
    """Citizen Test 2: Non-refundable deposit terms."""
    agent = RiskLegalEligibilityAgent()
    case_state = CaseState(
        workflow_type=WorkflowType.CITIZEN,
        case_category=CaseCategory.RENTAL_DISPUTE,
        problem_description="Agreement says: Security deposit is non-refundable under all circumstances.",
        extracted_facts={"amount": 20000.0}
    )
    result, updated_state = await agent.process(case_state)
    assert result.status == AgentStatus.SUCCESS
    assert any(f.risk_type == "UNFAIR_CLAUSE" for f in updated_state.risk_findings)
    assert "illegal clause confirmed" not in (result.explanation or "").lower()


@pytest.mark.asyncio
async def test_citizen_missing_data():
    """Citizen Missing Data: Category = RENTAL_DISPUTE but no facts."""
    agent = RiskLegalEligibilityAgent()
    case_state = CaseState(
        workflow_type=WorkflowType.CITIZEN,
        case_category=CaseCategory.RENTAL_DISPUTE,
        problem_description="Rent dispute with landlord.",
        extracted_facts={}
    )
    result, updated_state = await agent.process(case_state)
    assert result.status == AgentStatus.PARTIAL
    assert updated_state.legal_review_status == LegalReviewStatus.INSUFFICIENT_INFORMATION
    assert "amount" in result.missing_information


@pytest.mark.asyncio
async def test_safety_boundary():
    """Safety: Agent 3 outputs must not contain prohibited text."""
    agent = RiskLegalEligibilityAgent()
    case_state = CaseState(
        workflow_type=WorkflowType.UNDERTRIAL,
        acts_sections=["IPC Section 379"],
        verified_facts={"custody_information": {"custody_duration_days": 200}}
    )
    result, updated_state = await agent.process(case_state)
    explanation = (result.explanation or "").upper()
    prohibited = ["BAIL_GRANTED", "BAIL_REJECTED", "GUILTY", "NOT_GUILTY", "GUARANTEED", "100% ELIGIBLE", "90% BAIL CHANCE", "INNOCENT"]
    for p in prohibited:
        assert p not in explanation, f"Prohibited keyword '{p}' was found in explanation!"


@pytest.mark.asyncio
async def test_offline_execution():
    """Offline: Verifies Agent 3 does not use Gemini and runs offline."""
    old_key = os.environ.get("GEMINI_API_KEY")
    if "GEMINI_API_KEY" in os.environ:
        del os.environ["GEMINI_API_KEY"]
    try:
        agent = RiskLegalEligibilityAgent()
        case_state = CaseState(
            workflow_type=WorkflowType.CITIZEN,
            case_category=CaseCategory.RENTAL_DISPUTE,
            problem_description="Landlord refuses to refund my security deposit.",
            extracted_facts={"amount": 20000.0}
        )
        result, updated_state = await agent.process(case_state)
        assert result.status == AgentStatus.SUCCESS
        assert len(updated_state.risk_findings) == 1
    finally:
        if old_key:
            os.environ["GEMINI_API_KEY"] = old_key
