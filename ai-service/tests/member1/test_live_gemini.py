"""
Live Gemini API Integration Test for Agent 1 (Universal Intake Agent)
======================================================================
Location: ai-service/tests/member1/test_live_gemini.py

Runs only when GEMINI_API_KEY is available in environment/.env.
Gracefully skips if API rate limit or quota is reached.
"""

import os
import pytest
from dotenv import load_dotenv

load_dotenv()

from app.agents.member1.intake_agent import IntakeAgent, IntakeAgentError
from app.core.enums import WorkflowType, CaseCategory


@pytest.mark.asyncio
async def test_live_gemini_citizen_intake():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        pytest.skip("GEMINI_API_KEY not configured. Skipping live API integration test.")

    agent = IntakeAgent()
    input_text = "My landlord in Pune has not returned my ₹20,000 security deposit. I vacated the flat on 10 June 2026."

    try:
        result, case_state = await agent.process_text(text=input_text)
        assert result.status == "SUCCESS"
        assert case_state.workflow_type in (WorkflowType.CITIZEN, "CITIZEN")
        assert case_state.case_category in (CaseCategory.RENTAL_DISPUTE, "RENTAL_DISPUTE")
    except IntakeAgentError as e:
        if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
            pytest.skip("Gemini API rate limit / quota exceeded for current key. Test skipped.")
        raise


@pytest.mark.asyncio
async def test_live_gemini_undertrial_intake():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        pytest.skip("GEMINI_API_KEY not configured. Skipping live API integration test.")

    agent = IntakeAgent()
    input_text = "Intake for undertrial prisoner: CNR MHAH010012342023, FIR 102/2023 at Pune District Court under IPC 379."

    try:
        result, case_state = await agent.process_text(text=input_text)
        assert result.status == "SUCCESS"
        assert case_state.workflow_type in (WorkflowType.UNDERTRIAL, "UNDERTRIAL")
    except IntakeAgentError as e:
        if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
            pytest.skip("Gemini API rate limit / quota exceeded for current key. Test skipped.")
        raise
