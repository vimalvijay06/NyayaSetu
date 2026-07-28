"""
API Route — Agent 3: Risk & Legal Eligibility
"""

from fastapi import APIRouter, HTTPException
from app.agents.member1.risk_eligibility_agent import RiskEligibilityAgent
from app.schemas.agent_result import AgentRequest, AgentResponse
from app.services.government_knowledge_service import GovernmentKnowledgeService
from typing import Dict, Any, List

router = APIRouter()
agent = RiskEligibilityAgent()
gov_service = GovernmentKnowledgeService()


@router.post("/risk", response_model=AgentResponse)
async def process_risk(request: AgentRequest) -> AgentResponse:
    """Analyze legal risks in documents and screen undertrial eligibility."""
    agent_result, updated_state = await agent.process(request.case_state)
    return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)


@router.post("/risk-eligibility", response_model=AgentResponse)
async def process_risk_eligibility(request: AgentRequest) -> AgentResponse:
    """Analyze legal risks in documents and screen undertrial eligibility."""
    agent_result, updated_state = await agent.process(request.case_state)
    return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)


@router.post("/agent3/screen", response_model=AgentResponse)
async def process_agent3_screen(request: AgentRequest) -> AgentResponse:
    """Validate CaseState, evaluate local rules and return AgentResponse."""
    agent_result, updated_state = await agent.process(request.case_state)
    return AgentResponse(agent_result=agent_result, updated_case_state=updated_state)


@router.get("/agent3/knowledge/rules")
async def get_agent3_rules() -> List[Dict[str, Any]]:
    """Show which verified legal rules Agent 3 currently has loaded."""
    active_rules = gov_service.get_active_rules()
    res = []
    for r in active_rules:
        res.append({
            "rule_id": r.get("rule_id"),
            "act": r.get("act"),
            "section": r.get("section"),
            "source_authority": r.get("source_authority"),
            "source_status": r.get("source_status"),
            "version": r.get("version"),
            "verified_at": r.get("verified_at"),
            "effective": r.get("effective", True)
        })
    return res


@router.get("/agent3/knowledge/rules/{rule_id}")
async def get_agent3_rule_details(rule_id: str) -> Dict[str, Any]:
    """Retrieve specific rule details and provenance."""
    rule = gov_service.get_rule(rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail=f"Rule ID '{rule_id}' not found.")
    
    provenance = gov_service.get_source_metadata(rule_id)
    return {
        "rule_id": rule.get("rule_id"),
        "title": rule.get("title"),
        "act": rule.get("act"),
        "section": rule.get("section"),
        "required_facts": rule.get("required_facts"),
        "conditions": rule.get("conditions"),
        "exceptions": rule.get("exceptions"),
        "source_provenance": provenance
    }


@router.get("/agent3/health")
async def get_agent3_health() -> Dict[str, Any]:
    """Retrieve health of rule engine and knowledge archive."""
    healthy = gov_service.is_healthy()
    status_str = "healthy" if healthy else "unhealthy"
    engine_str = "available" if healthy else "unavailable"
    archive_str = "loaded" if healthy else "missing"
    
    return {
        "agent": "Agent 3",
        "status": status_str,
        "rule_engine": engine_str,
        "government_knowledge": archive_str,
        "bnss_479": archive_str,
        "gemini_required": False
    }
