"""
API Route — Agent 2: Legal Reasoning & Case Verification
"""

from fastapi import APIRouter, HTTPException, status
from app.agents.member1.legal_reasoning_verification_agent import LegalReasoningVerificationAgent
from app.schemas.agent_result import AgentRequest, AgentResponse
from app.core.enums import AgentStatus

router = APIRouter()
agent = LegalReasoningVerificationAgent()


def _map_error_to_http(errors: list, explanation: str) -> HTTPException:
    """Map internal error codes from AgentResult to appropriate HTTPExceptions."""
    if not errors:
        return HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error_code": "PROCESSING_ERROR", "message": explanation}
        )
    
    code = errors[0]
    
    if code in ("INVALID_CASE_STATE", "UNKNOWN_WORKFLOW", "INSUFFICIENT_CASE_INFORMATION", "INVALID_CNR", "VALIDATION_ERROR"):
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error_code": code, "message": explanation}
        )
        
    if code in ("GEMINI_NOT_CONFIGURED", "LEGAL_KNOWLEDGE_NOT_AVAILABLE", "CASE_DATA_PROVIDER_NOT_CONFIGURED"):
        return HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"error_code": code, "message": explanation}
        )
        
    if code == "GEMINI_RATE_LIMIT":
        return HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={"error_code": code, "message": "Gemini rate limit exceeded. Please try again later."}
        )
        
    if code in ("GEMINI_INVALID_RESPONSE", "CASE_DATA_PROVIDER_ERROR"):
        return HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error_code": code, "message": explanation}
        )
        
    if code == "CASE_NOT_FOUND_IN_CONFIGURED_PROVIDER":
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error_code": code, "message": explanation}
        )
        
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail={"error_code": code, "message": explanation}
    )


@router.post("/reasoning", response_model=AgentResponse)
async def process_reasoning(request: AgentRequest) -> AgentResponse:
    """Execute legal reasoning and case information verification."""
    try:
        agent_result, updated_state = await agent.process(request.case_state)
        if agent_result.status == AgentStatus.FAILED:
            raise _map_error_to_http(agent_result.errors, agent_result.explanation or "Processing failed.")
        return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error_code": "PROCESSING_ERROR", "message": str(e)}
        )
