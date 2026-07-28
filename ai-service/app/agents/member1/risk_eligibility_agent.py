"""
MEMBER 1 — AGENT 3: RISK & LEGAL ELIGIBILITY AGENT
===================================================
Owner: MEMBER 1
File: ai-service/app/agents/member1/risk_eligibility_agent.py
"""

from typing import List, Tuple, Dict, Any, Optional
from app.core.constants import AGENT_RISK_ELIGIBILITY
from app.core.enums import AgentStatus, LegalReviewStatus, RiskSeverity, WorkflowType
from app.schemas.agent_result import AgentResult
from app.schemas.case_state import CaseState, RiskFinding, RiskFlag
from app.services.eligibility_service import EligibilityService
from app.services.gemini_service import GeminiService
from app.core.config import settings


class RiskLegalEligibilityAgent:
    """
    Agent 3: Risk & Legal Eligibility Agent.
    Evaluates documents and structured case states for legal risks and eligibility review indicators.
    Offline first. Generative explanation layer is entirely optional.
    """

    def __init__(
        self,
        eligibility_service: Optional[EligibilityService] = None,
        gemini_service: Optional[GeminiService] = None
    ):
        self.agent_name = AGENT_RISK_ELIGIBILITY
        self.eligibility_service = eligibility_service or EligibilityService()
        self.gemini_service = gemini_service or GeminiService()

    async def process(self, case_state: Any) -> Tuple[AgentResult, CaseState]:
        """
        Process risk screening and legal eligibility check.
        Accepts dict or CaseState object.
        """
        if isinstance(case_state, dict):
            try:
                case_state = CaseState.model_validate(case_state)
            except Exception:
                result = AgentResult(
                    agent_name=self.agent_name,
                    case_id="UNKNOWN",
                    status=AgentStatus.FAILED,
                    explanation="Invalid CaseState dictionary structure.",
                    errors=["INVALID_CASE_STATE"]
                )
                return result, None

        if not case_state or not isinstance(case_state, CaseState):
            result = AgentResult(
                agent_name=self.agent_name,
                case_id="UNKNOWN",
                status=AgentStatus.FAILED,
                explanation="Invalid case state provided.",
                errors=["INVALID_CASE_STATE"]
            )
            return result, case_state

        workflow = case_state.workflow_type
        # Handle string or Enum
        workflow_str = str(workflow)
        if hasattr(workflow, "value"):
            workflow_str = workflow.value

        if workflow_str == WorkflowType.CITIZEN.value:
            return await self.process_citizen_risk(case_state)
        elif workflow_str == WorkflowType.UNDERTRIAL.value:
            return await self.process_undertrial_eligibility(case_state)
        else:
            # Unknown workflow
            updated_state = case_state.model_copy(deep=True)
            updated_state.legal_review_status = LegalReviewStatus.INSUFFICIENT_INFORMATION
            updated_state.human_review_required = True
            
            result = AgentResult(
                agent_name=self.agent_name,
                case_id=case_state.case_id,
                status=AgentStatus.FAILED,
                explanation="Workflow type is unknown. More information is required.",
                errors=["MORE_INFORMATION_REQUIRED"],
                missing_information=["workflow_type"],
                human_review_required=True
            )
            return result, updated_state

    async def process_citizen_risk(self, case_state: CaseState) -> Tuple[AgentResult, CaseState]:
        """
        Citizen Mode: Perform contract risk screening and detect concerning clauses.
        """
        updated_state = case_state.model_copy(deep=True)
        
        # 1. Run local rules
        findings, missing_info, priority_score, explanation = self.eligibility_service.evaluate_citizen_risks(updated_state)
        
        # 2. Update new fields in CaseState
        updated_state.risk_findings = findings
        updated_state.screening_priority_score = priority_score
        if missing_info:
            updated_state.missing_information = list(set((updated_state.missing_information or []) + missing_info))
            updated_state.legal_review_status = LegalReviewStatus.INSUFFICIENT_INFORMATION
            updated_state.human_review_required = True
        else:
            updated_state.legal_review_status = (
                LegalReviewStatus.LEGAL_REVIEW_REQUIRED if findings else LegalReviewStatus.NO_CURRENT_AUTOMATED_FLAG
            )
            updated_state.human_review_required = any(f.human_review_required for f in findings)

        # 3. Map findings to old risk_flags field for backward compatibility
        flags = []
        for f in findings:
            sev_str = str(f.severity).upper()
            if sev_str == "CRITICAL" or sev_str == "HIGH":
                sev_enum = RiskSeverity.HIGH
            elif sev_str == "MEDIUM":
                sev_enum = RiskSeverity.MEDIUM
            elif sev_str == "LOW":
                sev_enum = RiskSeverity.LOW
            else:
                sev_enum = RiskSeverity.INFORMATIONAL

            flags.append(RiskFlag(
                flag_type=f.risk_type,
                clause_text=f.evidence,
                flag_reason=f.description,
                severity=sev_enum,
                human_review_required=f.human_review_required
            ))
        updated_state.risk_flags = flags

        # 4. Build AgentResult
        agent_status = AgentStatus.SUCCESS
        if missing_info:
            agent_status = AgentStatus.PARTIAL

        result = AgentResult(
            agent_name=self.agent_name,
            case_id=updated_state.case_id,
            status=agent_status,
            data={
                "risk_findings_count": len(findings),
                "screening_priority_score": priority_score,
                "legal_review_status": updated_state.legal_review_status
            },
            explanation=explanation,
            sources=[{"rule_id": "CIT_RENT_01", "source_reference": "PROTOTYPE_SCREENING_RULE"}],
            missing_information=missing_info,
            human_review_required=updated_state.human_review_required
        )
        
        return result, updated_state

    async def process_undertrial_eligibility(self, case_state: CaseState) -> Tuple[AgentResult, CaseState]:
        """
        Undertrial Mode: Evaluate eligibility for legal aid/review screening using deterministic criteria.
        Optional Gemini explanation layer.
        """
        updated_state = case_state.model_copy(deep=True)

        # 1. Run local rules
        status, reasons, missing_info, priority_score, data_payload = self.eligibility_service.evaluate_undertrial_eligibility(updated_state)

        # 2. Update new fields in CaseState
        updated_state.eligibility_screening = {
            "status": status,
            "reasons": reasons,
            "data": data_payload
        }
        updated_state.screening_priority_score = priority_score
        
        if missing_info:
            updated_state.missing_information = list(set((updated_state.missing_information or []) + missing_info))

        # 3. Update old review status for backward compatibility
        if status == "INSUFFICIENT_INFORMATION":
            updated_state.legal_review_status = LegalReviewStatus.INSUFFICIENT_INFORMATION
            updated_state.human_review_required = True
            agent_status = AgentStatus.FAILED
            errors_list = ["MORE_INFORMATION_REQUIRED"]
        elif status == "HUMAN_REVIEW_REQUIRED":
            updated_state.legal_review_status = LegalReviewStatus.HUMAN_REVIEW_REQUIRED
            updated_state.human_review_required = True
            agent_status = AgentStatus.SUCCESS
            errors_list = ["VERIFICATION_DISCREPANCY_DETECTED"]
        elif status == "POTENTIALLY_ELIGIBLE_FOR_REVIEW":
            updated_state.legal_review_status = LegalReviewStatus.LEGAL_REVIEW_REQUIRED
            updated_state.human_review_required = True
            agent_status = AgentStatus.SUCCESS
            errors_list = []
        else:
            updated_state.legal_review_status = LegalReviewStatus.NO_CURRENT_AUTOMATED_FLAG
            updated_state.human_review_required = False
            agent_status = AgentStatus.SUCCESS
            errors_list = []

        explanation = reasons[0] if reasons else "Undertrial legal screening completed."

        # Fetch provenance registry metadata for active sources
        rule_ids = data_payload.get("rules_evaluated", [])
        sources_list = []
        for r_id in rule_ids:
            meta = self.eligibility_service.gov_service.get_source_metadata(r_id)
            if meta:
                sources_list.append(meta)
        if not sources_list:
            sources_list = [{"source_status": "PROTOTYPE_NOT_FOR_LEGAL_RELIANCE"}]

        # 4. Optional plain-language explanation via Gemini
        if getattr(settings, "GEMINI_ENABLED", True) and getattr(settings, "AGENT3_GEMINI_EXPLANATION_ENABLED", True):
            try:
                # Retrieve first metadata block as reference
                source_meta = sources_list[0] if sources_list else None
                gemini_expl = await self.gemini_service.generate_screening_explanation(
                    status=status,
                    triggered_rules=rule_ids,
                    calculations=data_payload.get("calculation_details", {}),
                    missing_info=missing_info,
                    source_metadata=source_meta
                )
                if gemini_expl:
                    explanation = gemini_expl
            except Exception:
                # Fail silently and fall back to local explanation
                pass

        # 5. Build AgentResult
        result = AgentResult(
            agent_name=self.agent_name,
            case_id=updated_state.case_id,
            status=agent_status,
            data={
                "eligibility_status": status,
                "reasons": reasons,
                "screening_priority_score": priority_score,
                "data_payload": data_payload
            },
            explanation=explanation,
            sources=sources_list,
            missing_information=missing_info,
            human_review_required=updated_state.human_review_required,
            errors=errors_list if errors_list else None
        )

        return result, updated_state


# Backward compatible alias definition
RiskEligibilityAgent = RiskLegalEligibilityAgent
