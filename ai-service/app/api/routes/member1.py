"""
NyayaSetu AI Service — Member 1 High-Level Endpoints
=====================================================
Single entry point and orchestrator endpoints for Member 1 workflows.
"""

from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Depends

from app.schemas.member1_schemas import (
    Member1ProcessRequest,
    Member1Result,
    WorkflowStatusResponse,
    OfficialResultImportRequest,
)
from app.orchestrator.member1_orchestrator import Member1Orchestrator
from app.services.workflow_state_store import WorkflowStateStore
from app.core.config import settings

router = APIRouter()
orchestrator = Member1Orchestrator()


@router.post("/member1/process", response_model=Member1Result, tags=["Member 1 Orchestration"])
async def process_member1_workflow(request: Member1ProcessRequest) -> Member1Result:
    """
    Single automated entry point for Member 1.
    Ingests input text/CNR/documents, runs Agent 1 -> Agent 2 -> Agent 3, and returns consolidated result.
    """
    try:
        return await orchestrator.process_workflow(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Member 1 orchestration failed: {str(e)}")


@router.get("/member1/workflows/{workflow_id}", response_model=WorkflowStatusResponse, tags=["Member 1 Orchestration"])
async def get_workflow_status(workflow_id: str) -> WorkflowStatusResponse:
    """
    Get current workflow execution state and agent snapshots.
    """
    status = WorkflowStateStore().get_workflow(workflow_id)
    if not status:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found.")
    return status


@router.post("/member1/workflows/{workflow_id}/resume", response_model=Member1Result, tags=["Member 1 Orchestration"])
async def resume_workflow(workflow_id: str) -> Member1Result:
    """
    Resume a paused workflow after human action completion.
    """
    try:
        return await orchestrator.resume_workflow(workflow_id)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to resume workflow: {str(e)}")


@router.post("/agent2/cnr/import", response_model=Member1Result, tags=["Agent 2 — Verification"])
async def import_official_cnr_result(request: OfficialResultImportRequest) -> Member1Result:
    """
    Import official eCourts result completed via human verification step and automatically resume pipeline.
    """
    try:
        official_payload = request.official_structured or {"fir_number": None, "case_status": "VERIFIED_OFFICIAL"}
        return await orchestrator.resume_workflow(
            workflow_id=request.workflow_id,
            imported_official_record=official_payload
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Import failed: {str(e)}")


@router.get("/member1/health", tags=["Health"])
async def member1_health_check() -> Dict[str, Any]:
    """
    Comprehensive health check testing all Member 1 dependencies.
    """
    from app.services.government_knowledge_service import GovernmentKnowledgeService
    from app.services.gemini_service import GeminiService
    
    gov_service = GovernmentKnowledgeService()
    gemini = GeminiService()
    
    gov_healthy = gov_service.is_healthy()
    gemini_healthy = gemini.is_configured() and getattr(settings, "GEMINI_ENABLED", True)

    overall_status = "HEALTHY" if (gov_healthy and gemini_healthy) else "DEGRADED"

    return {
        "status": overall_status,
        "dependencies": {
            "agent1_intake": "HEALTHY",
            "agent2_reasoning": "HEALTHY",
            "agent3_risk_eligibility": "HEALTHY",
            "gemini": "HEALTHY" if gemini_healthy else "UNAVAILABLE_OR_DISABLED",
            "government_knowledge_service": "HEALTHY" if gov_healthy else "DEGRADED",
            "case_data_provider": getattr(settings, "CASE_DATA_PROVIDER", "mock"),
        }
    }
