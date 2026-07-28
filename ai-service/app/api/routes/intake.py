"""
API Route — Agent 1: Universal Intake Agent
===========================================
Endpoints:
- POST /api/intake/text: Process user input text
- POST /api/intake/file: Process uploaded PDF, Image, or Audio document
- POST /api/intake: Standard CaseState execution route
"""

from typing import Optional
from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.agents.member1.intake_agent import IntakeAgent, IntakeAgentError
from app.schemas.agent_result import AgentRequest, AgentResponse
from app.schemas.intake_schemas import IntakeTextRequest

router = APIRouter()
agent = IntakeAgent()


def _handle_intake_error(e: Exception) -> HTTPException:
    """Map internal service and intake errors to clean HTTP response exceptions."""
    if isinstance(e, IntakeAgentError):
        code, msg = e.code, e.message
    else:
        code, msg = "PROCESSING_ERROR", str(e)

    # 429 Too Many Requests (Gemini rate limit / quota)
    if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "Quota exceeded" in msg:
        return HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={"error_code": "GEMINI_RATE_LIMIT", "message": "Gemini API rate limit / quota exceeded for current key. Please try again later."}
        )

    # 400 Bad Request errors
    if code in ("EMPTY_INPUT", "UNSUPPORTED_FILE_TYPE", "INVALID_PDF", "PDF_TEXT_NOT_FOUND", "INVALID_IMAGE", "PDF_ENCRYPTED"):
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail={"error_code": code, "message": msg})

    # 503 Service Unavailable (unconfigured hardware/APIs)
    if code in ("GEMINI_NOT_CONFIGURED", "OCR_NOT_CONFIGURED", "SPEECH_SERVICE_NOT_CONFIGURED"):
        return HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail={"error_code": code, "message": msg})

    # 502 Bad Gateway
    if code == "GEMINI_RESPONSE_INVALID":
        return HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail={"error_code": code, "message": msg})

    # 500 Internal Server Error
    return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail={"error_code": "PROCESSING_ERROR", "message": msg})


@router.post(
    "/intake/text",
    response_model=AgentResponse,
    summary="Process Raw Text Input",
    description="Extracts structured legal facts and classifies workflow (CITIZEN/UNDERTRIAL) from raw text description."
)
async def process_text_intake(request: IntakeTextRequest) -> AgentResponse:
    """Process plain text legal problem or case description."""
    try:
        agent_result, updated_state = await agent.process_text(
            text=request.text,
            language=request.language or "en",
            user_cnr=request.cnr,
            case_id=request.case_id,
            input_type=request.input_type,
        )
        return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)
    except Exception as e:
        raise _handle_intake_error(e)


@router.post(
    "/intake/file",
    response_model=AgentResponse,
    summary="Process Uploaded Document / File",
    description="Extracts text from PDF, image (OCR), or audio (voice) files and converts to structured CaseState."
)
async def process_file_intake(
    file: UploadFile = File(...),
    language: Optional[str] = Form("en"),
    case_id: Optional[str] = Form(None),
) -> AgentResponse:
    """Process uploaded file bytes and extract structured intake information."""
    try:
        file_bytes = await file.read()
        agent_result, updated_state = await agent.process_file(
            file_bytes=file_bytes,
            filename=file.filename or "uploaded_file",
            content_type=file.content_type or "",
            language=language or "en",
            case_id=case_id,
        )
        return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)
    except Exception as e:
        raise _handle_intake_error(e)


@router.post(
    "/intake",
    response_model=AgentResponse,
    summary="Standard CaseState Pipeline Intake",
    description="Standard multi-agent pipeline route accepting existing CaseState payload."
)
async def process_intake(request: AgentRequest) -> AgentResponse:
    """Process standard CaseState object through Universal Intake Agent."""
    try:
        agent_result, updated_state = await agent.process(request.case_state)
        return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)
    except Exception as e:
        raise _handle_intake_error(e)
