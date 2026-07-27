"""
MEMBER 1 — AGENT 1: UNIVERSAL INTAKE AGENT
===========================================
Owner: MEMBER 1
File: ai-service/app/agents/member1/intake_agent.py

PURPOSE:
Convert raw user input (text, PDF, image, audio, CNR) into structured case information.

Flow:
User Input / File
  ↓
Extraction Service (DocumentService / OCRService / SpeechService)
  ↓
Text Normalisation (CNR normalization)
  ↓
Gemini Structured Extraction (GeminiService)
  ↓
Pydantic Validation (IntakeExtractionResult)
  ↓
CaseState & AgentResult update

CRITICAL OPERATIONAL & SAFETY RULES:
1. Performs EXTRACTION ONLY — does not perform legal advice or government verification.
2. Does NOT invent missing facts. Unknown information remains null or in missing_information.
3. Supports CITIZEN, UNDERTRIAL, and UNKNOWN workflows.
"""

from typing import Dict, Any, Tuple, Optional
from uuid import uuid4

from app.core.constants import AGENT_INTAKE
from app.core.enums import AgentStatus, InputType, WorkflowType
from app.schemas.agent_result import AgentResult
from app.schemas.case_state import CaseState, DocumentInfo
from app.schemas.intake_schemas import IntakeExtractionResult
from app.services.gemini_service import GeminiService, GeminiError
from app.services.document_service import DocumentService, DocumentExtractionError
from app.services.ocr_service import OCRService, OCRError
from app.services.speech_service import SpeechService, SpeechError
from app.utils.validation import normalize_cnr


class IntakeAgentError(Exception):
    """Base exception for Intake Agent processing errors."""
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


class IntakeAgent:
    """
    Agent 1: Universal Intake Agent.
    Transforms unstructured raw user inputs (multimodal) into structured facts.
    """

    def __init__(
        self,
        gemini_service: Optional[GeminiService] = None,
        document_service: Optional[DocumentService] = None,
        ocr_service: Optional[OCRService] = None,
        speech_service: Optional[SpeechService] = None,
    ):
        self.agent_name = AGENT_INTAKE
        self.gemini_service = gemini_service or GeminiService()
        self.document_service = document_service or DocumentService()
        self.ocr_service = ocr_service or OCRService()
        self.speech_service = speech_service or SpeechService()

    async def process_text(
        self,
        text: str,
        language: str = "en",
        user_cnr: Optional[str] = None,
        case_id: Optional[str] = None,
        input_type: InputType = InputType.TEXT,
    ) -> Tuple[AgentResult, CaseState]:
        """
        Process raw input text and generate updated CaseState & AgentResult.
        """
        if not text or not text.strip():
            raise IntakeAgentError("EMPTY_INPUT", "Input text is empty.")

        # Deterministic CNR normalization if user provided CNR explicitly
        normalized_user_cnr = normalize_cnr(user_cnr) if user_cnr else None

        # Call Gemini for structured extraction
        try:
            extraction: IntakeExtractionResult = await self.gemini_service.extract_structured_intake(text)
        except GeminiError as ge:
            raise IntakeAgentError(ge.code, ge.message)

        # Merge extracted facts into dictionaries
        cnr_final = normalized_user_cnr or normalize_cnr(extraction.cnr)
        
        dates_dict = {d.label: d.date_val for d in extraction.important_dates} if extraction.important_dates else {}
        facts_dict = {f.key: f.value for f in extraction.extracted_facts} if extraction.extracted_facts else {}
        custody_dict = {f.key: f.value for f in extraction.custody_facts} if extraction.custody_facts else {}

        case_state = CaseState(
            case_id=case_id or str(uuid4()),
            workflow_type=extraction.workflow_type,
            language=extraction.language_detected or language,
            input_type=input_type,
            case_category=extraction.case_category,
            problem_description=extraction.problem_description or text.strip(),
            cnr=cnr_final,
            fir_number=extraction.fir_number,
            district=extraction.district,
            court=extraction.court,
            acts_sections=extraction.acts_sections,
            extracted_facts={
                "amount": extraction.amount,
                "important_dates": dates_dict,
                "custody_info": custody_dict,
                "additional_facts": facts_dict,
            },
            missing_information=extraction.missing_information or [],
            human_review_required=False,
        )

        explanation = (
            f"Universal Intake Agent extracted case facts. Workflow classified as '{extraction.workflow_type}' "
            f"and category as '{extraction.case_category}'."
        )

        agent_result = AgentResult(
            agent_name=self.agent_name,
            case_id=case_state.case_id,
            status=AgentStatus.SUCCESS,
            data={
                "workflow_type": case_state.workflow_type,
                "case_category": case_state.case_category,
                "extracted_facts": case_state.extracted_facts,
                "cnr": case_state.cnr,
                "fir_number": case_state.fir_number,
            },
            explanation=explanation,
            missing_information=case_state.missing_information,
            human_review_required=False,
        )

        return agent_result, case_state

    async def process_file(
        self,
        file_bytes: bytes,
        filename: str,
        content_type: str,
        language: str = "en",
        case_id: Optional[str] = None,
    ) -> Tuple[AgentResult, CaseState]:
        """
        Extract text from file bytes (PDF, Image, or Audio) and process via Intake pipeline.
        """
        if not file_bytes or len(file_bytes) == 0:
            raise IntakeAgentError("EMPTY_INPUT", "Uploaded file is empty.")

        ext = filename.lower().split(".")[-1] if "." in filename else ""
        content_type_clean = content_type.lower() if content_type else ""

        extracted_text = ""
        input_type = InputType.OTHER
        doc_type_name = "DOCUMENT"

        # 1. PDF File
        if "pdf" in content_type_clean or ext == "pdf":
            input_type = InputType.PDF
            doc_type_name = "PDF Document"
            try:
                result = self.document_service.extract_text_from_pdf(file_bytes)
                if result.get("needs_ocr"):
                    try:
                        ocr_result = self.ocr_service.extract_text_from_image(file_bytes)
                        extracted_text = ocr_result.get("text", "")
                    except OCRError:
                        raise IntakeAgentError(
                            "PDF_TEXT_NOT_FOUND",
                            "PDF appears to be scanned and contains no extractable text. OCR is not configured."
                        )
                else:
                    extracted_text = result.get("text", "")
            except DocumentExtractionError as de:
                raise IntakeAgentError(de.code, de.message)

        # 2. Image File (PNG, JPG, JPEG)
        elif any(img in content_type_clean for img in ["image/", "png", "jpeg", "jpg"]) or ext in ["png", "jpg", "jpeg"]:
            input_type = InputType.IMAGE
            doc_type_name = "Image Document"
            try:
                ocr_result = self.ocr_service.extract_text_from_image(file_bytes)
                extracted_text = ocr_result.get("text", "")
            except OCRError as oe:
                raise IntakeAgentError(oe.code, oe.message)

        # 3. Audio File (WAV, MP3, M4A, OGG)
        elif any(aud in content_type_clean for aud in ["audio/", "mp3", "wav", "m4a", "ogg"]) or ext in ["mp3", "wav", "m4a", "ogg"]:
            input_type = InputType.VOICE_TEXT
            doc_type_name = "Voice Recording"
            try:
                speech_result = self.speech_service.transcribe_audio(file_bytes, language=language)
                extracted_text = speech_result.get("text", "")
            except SpeechError as se:
                raise IntakeAgentError(se.code, se.message)

        else:
            raise IntakeAgentError(
                "UNSUPPORTED_FILE_TYPE",
                f"Unsupported file format '{filename}' ({content_type}). Supported formats: PDF, PNG, JPG, JPEG, audio."
            )

        if not extracted_text or not extracted_text.strip():
            raise IntakeAgentError("EMPTY_INPUT", f"No readable text could be extracted from {doc_type_name} '{filename}'.")

        agent_result, case_state = await self.process_text(
            text=extracted_text,
            language=language,
            case_id=case_id,
            input_type=input_type,
        )

        doc_info = DocumentInfo(
            document_id=str(uuid4()),
            file_name=filename,
            document_type=input_type,
            file_path=None,
            ocr_text=None,
        )
        case_state.documents = [doc_info]

        return agent_result, case_state

    async def process(self, case_state: CaseState) -> Tuple[AgentResult, CaseState]:
        """
        Standard Agent interface pipeline processing for CaseState objects.
        """
        text_to_process = case_state.problem_description or ""
        if not text_to_process and case_state.cnr:
            text_to_process = f"Case CNR: {case_state.cnr}"

        if not text_to_process:
            raise IntakeAgentError("EMPTY_INPUT", "CaseState contains no problem description or input text.")

        return await self.process_text(
            text=text_to_process,
            language=case_state.language or "en",
            user_cnr=case_state.cnr,
            case_id=case_state.case_id,
            input_type=case_state.input_type or InputType.TEXT,
        )
