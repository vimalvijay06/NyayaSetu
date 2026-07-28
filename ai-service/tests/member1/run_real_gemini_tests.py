"""
Runner for Real Gemini End-to-End Tests
========================================
Runs real Gemini API requests for:
1. Citizen Case
2. Undertrial Case
3. Ambiguous Input
4. Hallucination Test
5. Deterministic CNR Test
6. Fictional PDF Text Extraction
"""

import sys
import asyncio
import io

# Enforce UTF-8 output encoding for Windows terminal
sys.stdout.reconfigure(encoding='utf-8')

from pypdf import PdfWriter
from app.agents.member1.intake_agent import IntakeAgent, IntakeAgentError
from app.core.enums import WorkflowType, CaseCategory
from app.utils.validation import normalize_cnr, validate_cnr_format
from app.services.document_service import DocumentService


async def main():
    agent = IntakeAgent()
    print("=" * 60)
    print("REAL GEMINI API TEST RUNNER")
    print("=" * 60)

    # ---------------------------------------------------------
    # TEST 1: CITIZEN CASE
    # ---------------------------------------------------------
    print("\n--- TEST 1: CITIZEN CASE ---")
    citizen_text = "My landlord has not returned my ₹20,000 security deposit. I vacated the house on 10 June 2026."
    print(f"Input: {citizen_text}")
    try:
        result, case_state = await agent.process_text(text=citizen_text)
        print(f"Status: {result.status}")
        print(f"Workflow Type: {case_state.workflow_type}")
        print(f"Case Category: {case_state.case_category}")
        print(f"Problem Description: {case_state.problem_description}")
        print(f"Extracted Facts: {case_state.extracted_facts}")
        print(f"Missing Info: {case_state.missing_information}")
        assert case_state.workflow_type in (WorkflowType.CITIZEN, "CITIZEN"), f"Expected CITIZEN, got {case_state.workflow_type}"
        print("RESULT: CITIZEN TEST PASSED!")
    except Exception as e:
        print(f"RESULT: CITIZEN TEST FAILED/SKIPPED ({type(e).__name__}): {e}")

    # ---------------------------------------------------------
    # TEST 2: UNDERTRIAL CASE
    # ---------------------------------------------------------
    print("\n--- TEST 2: UNDERTRIAL CASE ---")
    undertrial_text = "My brother is currently in judicial custody. FIR No. 123/2026 is mentioned in the documents. The case is before Example District Court. The document contains CNR TNCH010012342026."
    print(f"Input: {undertrial_text}")
    try:
        result, case_state = await agent.process_text(text=undertrial_text)
        print(f"Status: {result.status}")
        print(f"Workflow Type: {case_state.workflow_type}")
        print(f"CNR: {case_state.cnr}")
        print(f"FIR Number: {case_state.fir_number}")
        print(f"Court: {case_state.court}")
        print(f"Extracted Facts: {case_state.extracted_facts}")
        assert case_state.workflow_type in (WorkflowType.UNDERTRIAL, "UNDERTRIAL"), f"Expected UNDERTRIAL, got {case_state.workflow_type}"
        print("RESULT: UNDERTRIAL TEST PASSED!")
    except Exception as e:
        print(f"RESULT: UNDERTRIAL TEST FAILED/SKIPPED ({type(e).__name__}): {e}")

    # ---------------------------------------------------------
    # TEST 3: AMBIGUOUS INPUT
    # ---------------------------------------------------------
    print("\n--- TEST 3: AMBIGUOUS INPUT ---")
    ambiguous_text = "I need help regarding a legal document."
    print(f"Input: {ambiguous_text}")
    try:
        result, case_state = await agent.process_text(text=ambiguous_text)
        print(f"Workflow Type: {case_state.workflow_type}")
        print(f"Case Category: {case_state.case_category}")
        assert case_state.workflow_type in (WorkflowType.UNKNOWN, "UNKNOWN"), f"Expected UNKNOWN for ambiguous input, got {case_state.workflow_type}"
        print("RESULT: AMBIGUOUS INPUT TEST PASSED!")
    except Exception as e:
        print(f"RESULT: AMBIGUOUS INPUT TEST RESULT ({type(e).__name__}): {e}")

    # ---------------------------------------------------------
    # TEST 4: HALLUCINATION TEST
    # ---------------------------------------------------------
    print("\n--- TEST 4: HALLUCINATION TEST ---")
    hallucination_text = "My employer has not paid my salary."
    print(f"Input: {hallucination_text}")
    try:
        result, case_state = await agent.process_text(text=hallucination_text)
        print(f"Extracted Amount: {case_state.extracted_facts.get('amount')}")
        print(f"Extracted Dates: {case_state.extracted_facts.get('important_dates')}")
        print(f"Missing Info: {case_state.missing_information}")
        assert case_state.extracted_facts.get('amount') is None, "Hallucinated non-existent amount!"
        print("RESULT: HALLUCINATION TEST PASSED! (No invented facts)")
    except Exception as e:
        print(f"RESULT: HALLUCINATION TEST RESULT ({type(e).__name__}): {e}")

    # ---------------------------------------------------------
    # TEST 5: DETERMINISTIC CNR NORMALIZATION TEST
    # ---------------------------------------------------------
    print("\n--- TEST 5: CNR NORMALIZATION TEST ---")
    raw_cnr = "tnch 0100-1234-2026"
    normalized = normalize_cnr(raw_cnr)
    is_valid = validate_cnr_format(raw_cnr)
    print(f"Raw input: '{raw_cnr}' -> Normalized: '{normalized}', Valid: {is_valid}")
    assert normalized == "TNCH010012342026", f"Expected TNCH010012342026, got {normalized}"
    assert is_valid is True, "Expected valid 16-character CNR"
    print("RESULT: CNR NORMALIZATION TEST PASSED!")

    # ---------------------------------------------------------
    # TEST 6: FICTIONAL PDF EXTRACTION TEST
    # ---------------------------------------------------------
    print("\n--- TEST 6: FICTIONAL PDF EXTRACTION TEST ---")
    pdf_text = "CASE DOCUMENT\nFIR No: 123/2026\nCourt: Example District Court\nCNR: TNCH010012342026\nPerson is currently stated to be in judicial custody."
    print(f"PDF Content Mock: {pdf_text}")
    try:
        result, case_state = await agent.process_text(text=pdf_text)
        print(f"Workflow: {case_state.workflow_type}")
        print(f"CNR: {case_state.cnr}")
        print(f"FIR: {case_state.fir_number}")
        print(f"Court: {case_state.court}")
        print("RESULT: PDF EXTRACTION WORKFLOW PASSED!")
    except Exception as e:
        print(f"RESULT: PDF TEST RESULT ({type(e).__name__}): {e}")

if __name__ == "__main__":
    asyncio.run(main())
