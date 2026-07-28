"""
Unit Tests for Agent 1 — Universal Intake Agent
================================================
Location: ai-service/tests/member1/test_intake_agent.py

Covers:
1. Citizen text intake (mocked Gemini)
2. Undertrial text intake (mocked Gemini)
3. Empty input validation
4. Missing Gemini configuration error handling
5. Invalid file type error handling
6. Text-based PDF extraction
7. Invalid PDF handling
8. OCR / Speech unconfigured safety handling
"""

import io
import pytest
from unittest.mock import AsyncMock, MagicMock

from pypdf import PdfWriter

from app.agents.member1.intake_agent import IntakeAgent, IntakeAgentError
from app.core.enums import CaseCategory, WorkflowType
from app.schemas.intake_schemas import DateFact, FactItem, IntakeExtractionResult
from app.services.document_service import DocumentService, DocumentExtractionError
from app.services.gemini_service import GeminiError, GeminiService
from app.services.ocr_service import OCRError, OCRService
from app.services.speech_service import SpeechError, SpeechService


# ============================================================
# Test 1: Citizen Text Intake (Mocked Gemini)
# ============================================================
@pytest.mark.asyncio
async def test_citizen_text_intake():
    mock_gemini = MagicMock(spec=GeminiService)
    mock_gemini.is_configured.return_value = True
    mock_gemini.extract_structured_intake = AsyncMock(
        return_value=IntakeExtractionResult(
            workflow_type=WorkflowType.CITIZEN,
            case_category=CaseCategory.RENTAL_DISPUTE,
            problem_description="Landlord withholding deposit of 20000 after tenant vacated.",
            amount=20000.0,
            important_dates=[DateFact(label="vacated_date", date_val="2026-06-10")],
            extracted_facts=[FactItem(key="landlord_issue", value="true")],
            missing_information=["rental_agreement_copy", "bank_transfer_receipt"],
            language_detected="en",
        )
    )

    agent = IntakeAgent(gemini_service=mock_gemini)
    input_text = "My landlord has not returned my ₹20,000 security deposit. I vacated on 10 June 2026."

    result, case_state = await agent.process_text(text=input_text)

    assert result.status == "SUCCESS"
    assert case_state.workflow_type == WorkflowType.CITIZEN
    assert case_state.case_category == CaseCategory.RENTAL_DISPUTE
    assert case_state.extracted_facts["amount"] == 20000.0
    assert "rental_agreement_copy" in case_state.missing_information


# ============================================================
# Test 2: Undertrial Text Intake (Mocked Gemini)
# ============================================================
@pytest.mark.asyncio
async def test_undertrial_text_intake():
    mock_gemini = MagicMock(spec=GeminiService)
    mock_gemini.is_configured.return_value = True
    mock_gemini.extract_structured_intake = AsyncMock(
        return_value=IntakeExtractionResult(
            workflow_type=WorkflowType.UNDERTRIAL,
            case_category=CaseCategory.UNDERTRIAL_SUPPORT,
            problem_description="Undertrial prisoner custody review for bail eligibility.",
            cnr="MHAH010012342023",
            fir_number="FIR-102/2023",
            court="District & Sessions Court, Pune",
            district="Pune",
            acts_sections=["IPC 379", "IPC 411"],
            custody_facts=[FactItem(key="detention_days", value="180")],
            missing_information=["chargesheet_copy"],
            language_detected="en",
        )
    )

    agent = IntakeAgent(gemini_service=mock_gemini)
    input_text = "Bail review request for CNR MHAH010012342023, FIR 102/2023 in Pune District Court."

    result, case_state = await agent.process_text(text=input_text)

    assert result.status == "SUCCESS"
    assert case_state.workflow_type == WorkflowType.UNDERTRIAL
    assert case_state.cnr == "MHAH010012342023"
    assert case_state.fir_number == "FIR-102/2023"
    assert case_state.court == "District & Sessions Court, Pune"


# ============================================================
# Test 3: Empty Input Validation Error
# ============================================================
@pytest.mark.asyncio
async def test_empty_input_validation():
    agent = IntakeAgent()
    with pytest.raises(IntakeAgentError) as exc_info:
        await agent.process_text(text="   ")
    assert exc_info.value.code == "EMPTY_INPUT"


# ============================================================
# Test 4: Missing Gemini Configuration Controlled Error
# ============================================================
@pytest.mark.asyncio
async def test_missing_gemini_config_error():
    mock_gemini = MagicMock(spec=GeminiService)
    mock_gemini.is_configured.return_value = False
    mock_gemini.extract_structured_intake = AsyncMock(
        side_effect=GeminiError("GEMINI_NOT_CONFIGURED", "Gemini API key is not configured.")
    )

    agent = IntakeAgent(gemini_service=mock_gemini)
    with pytest.raises(IntakeAgentError) as exc_info:
        await agent.process_text(text="Sample text description.")
    assert exc_info.value.code == "GEMINI_NOT_CONFIGURED"


# ============================================================
# Test 5: Invalid File Type Error
# ============================================================
@pytest.mark.asyncio
async def test_invalid_file_type_error():
    agent = IntakeAgent()
    with pytest.raises(IntakeAgentError) as exc_info:
        await agent.process_file(
            file_bytes=b"executable content",
            filename="malicious.exe",
            content_type="application/octet-stream"
        )
    assert exc_info.value.code == "UNSUPPORTED_FILE_TYPE"


# ============================================================
# Test 6: Text-based PDF Extraction
# ============================================================
def test_pdf_text_extraction():
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    pdf_buffer = io.BytesIO()
    writer.write(pdf_buffer)
    pdf_bytes = pdf_buffer.getvalue()

    doc_service = DocumentService()
    result = doc_service.extract_text_from_pdf(pdf_bytes)
    assert result["num_pages"] == 1
    assert "is_scanned" in result


# ============================================================
# Test 7: Invalid PDF Controlled Error
# ============================================================
def test_invalid_pdf_error():
    doc_service = DocumentService()
    with pytest.raises(DocumentExtractionError) as exc_info:
        doc_service.extract_text_from_pdf(b"NOT_A_PDF_HEADER_DATA")
    assert exc_info.value.code == "INVALID_PDF"


# ============================================================
# Test 8: OCR Service Unconfigured Safety Handling
# ============================================================
def test_ocr_unconfigured_safety():
    ocr_service = OCRService()
    with pytest.raises(OCRError) as exc_info:
        ocr_service.extract_text_from_image(b"INVALID_IMAGE_BYTES")
    assert exc_info.value.code in ("INVALID_IMAGE", "OCR_NOT_CONFIGURED")


# ============================================================
# Test 9: Speech Service Unconfigured Safety Handling
# ============================================================
def test_speech_unconfigured_safety():
    speech_service = SpeechService()
    with pytest.raises(SpeechError) as exc_info:
        speech_service.transcribe_audio(b"AUDIO_BYTES_DUMMY")
    assert exc_info.value.code == "SPEECH_SERVICE_NOT_CONFIGURED"


# ============================================================
# Test 10: OCR Service is_configured reports True (Tesseract installed)
# ============================================================
def test_ocr_service_configured():
    """Verify OCRService detects the Tesseract binary correctly."""
    ocr_service = OCRService()
    assert ocr_service.is_configured(), (
        "OCRService.is_configured() returned False — "
        "Tesseract binary not found. Check TESSERACT_CMD in .env."
    )


# ============================================================
# Test 11: Live OCR — extract text from a real generated image
# ============================================================
def test_ocr_live_image_extraction():
    """
    Live OCR test: generates a synthetic PNG with known text,
    runs it through the real Tesseract engine, and checks extraction.
    No mocks — this validates the full OCR pipeline end-to-end.
    """
    from PIL import Image, ImageDraw, ImageFont
    import io as _io

    ocr_service = OCRService()

    if not ocr_service.is_configured():
        pytest.skip("Tesseract not configured — skipping live OCR test.")

    # Create a white 400x100 image with black text
    img = Image.new("RGB", (400, 80), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    test_text = "CNR MHAH010012342023 FIR 102/2023"
    # Use default font (no external font needed)
    draw.text((10, 20), test_text, fill=(0, 0, 0))

    buffer = _io.BytesIO()
    img.save(buffer, format="PNG")
    image_bytes = buffer.getvalue()

    result = ocr_service.extract_text_from_image(image_bytes)

    assert isinstance(result, dict)
    assert "text" in result
    assert "has_text" in result
    assert "confidence" in result
    # OCR should extract at least some of the text
    extracted = result["text"].upper().replace(" ", "")
    assert result["has_text"] is True, (
        f"OCR returned has_text=False. Extracted: '{result['text']}'"
    )
    # Check at least the word CNR or MHAH was picked up
    assert any(kw in result["text"].upper() for kw in ["CNR", "MHAH", "FIR", "102"]), (
        f"OCR did not extract expected keywords. Got: '{result['text']}'"
    )

