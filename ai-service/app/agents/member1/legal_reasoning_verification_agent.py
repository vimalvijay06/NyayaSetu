"""
MEMBER 1 — AGENT 2: LEGAL REASONING & CASE VERIFICATION AGENT
================================================================
Owner: MEMBER 1
File: ai-service/app/agents/member1/legal_reasoning_verification_agent.py
"""

import os
import json
import re
from typing import Optional, Tuple, List, Any, Dict
from datetime import datetime

from app.core.constants import AGENT_LEGAL_REASONING, MORE_INFORMATION_REQUIRED, HUMAN_REVIEW_REQUIRED
from app.core.enums import AgentStatus, WorkflowType, CaseCategory
from app.schemas.agent_result import AgentResult
from app.schemas.case_state import CaseState, LegalSource
from app.schemas.verification_schemas import CitizenReasoningResult, FieldVerification, CaseVerificationResult
from app.services.gemini_service import GeminiService, GeminiError
from app.services.case_data_service import CaseDataService, CaseDataServiceError
from app.services.case_verification_service import CaseVerificationService
from app.utils.validation import validate_cnr_format, normalize_cnr


try:
    from google.genai import types
except ImportError:
    types = None


class LegalReasoningVerificationAgentError(Exception):
    """Base exception for Legal Reasoning Verification Agent errors."""
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


class LegalReasoningVerificationAgent:
    """
    Agent 2: Legal Reasoning & Case Verification Agent.
    Grounded legal reasoning in CITIZEN mode. Official case verification in UNDERTRIAL mode.
    """

    def __init__(
        self,
        gemini_service: Optional[GeminiService] = None,
        case_data_service: Optional[CaseDataService] = None,
        verification_service: Optional[CaseVerificationService] = None
    ):
        self.agent_name = AGENT_LEGAL_REASONING
        self.gemini_service = gemini_service or GeminiService()
        self.case_data_service = case_data_service or CaseDataService()
        self.verification_service = verification_service or CaseVerificationService()

    async def process(self, case_state: Any) -> Tuple[AgentResult, CaseState]:
        """
        Process case through Agent 2 based on workflow type.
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
            # Controlled error response for invalid case state
            result = AgentResult(
                agent_name=self.agent_name,
                case_id=getattr(case_state, "case_id", "UNKNOWN") if case_state else "UNKNOWN",
                status=AgentStatus.FAILED,
                explanation="Invalid case state provided.",
                errors=["INVALID_CASE_STATE"]
            )
            return result, case_state

        if case_state.workflow_type == WorkflowType.CITIZEN:
            return await self.process_citizen_case(case_state)
        elif case_state.workflow_type == WorkflowType.UNDERTRIAL:
            return await self.process_undertrial_case(case_state)
        else:
            # UNKNOWN workflow
            updated_state = case_state.model_copy(deep=True)
            updated_state.human_review_required = True
            result = AgentResult(
                agent_name=self.agent_name,
                case_id=case_state.case_id,
                status=AgentStatus.FAILED,
                explanation="Workflow type is unknown or unhandled. More information is required.",
                errors=["UNKNOWN_WORKFLOW", MORE_INFORMATION_REQUIRED],
                human_review_required=True
            )
            return result, updated_state

    async def process_citizen_case(self, case_state: CaseState) -> Tuple[AgentResult, CaseState]:
        """
        Citizen mode: Classify legal issue, retrieve verified legal info, identify routes & missing facts.
        """
        updated_state = case_state.model_copy(deep=True)
        category = updated_state.case_category

        # 1. Load verified legal knowledge
        current_dir = os.path.dirname(os.path.abspath(__file__))
        knowledge_path = os.path.abspath(os.path.join(current_dir, "..", "..", "knowledge", "laws", "citizen_legal_routes.json"))
        
        if not os.path.exists(knowledge_path):
            result = AgentResult(
                agent_name=self.agent_name,
                case_id=updated_state.case_id,
                status=AgentStatus.FAILED,
                explanation="Local verified legal knowledge database is not available.",
                errors=["LEGAL_KNOWLEDGE_NOT_AVAILABLE"]
            )
            return result, updated_state

        try:
            with open(knowledge_path, "r", encoding="utf-8") as f:
                laws_db: List[Dict[str, Any]] = json.load(f)
        except Exception as e:
            result = AgentResult(
                agent_name=self.agent_name,
                case_id=updated_state.case_id,
                status=AgentStatus.FAILED,
                explanation=f"Failed to read legal knowledge database: {str(e)}",
                errors=["PROCESSING_ERROR"]
            )
            return result, updated_state

        # Find matching law record
        matched_law = None
        category_str = category.value if hasattr(category, "value") else str(category)
        
        for law in laws_db:
            if law.get("category") == category_str:
                matched_law = law
                break

        if not matched_law:
            # Category not supported or not present in verified database
            result = AgentResult(
                agent_name=self.agent_name,
                case_id=updated_state.case_id,
                status=AgentStatus.FAILED,
                explanation="Insufficient verified legal information for the classified category.",
                errors=["INSUFFICIENT_VERIFIED_LEGAL_INFORMATION"],
                missing_information=updated_state.missing_information
            )
            return result, updated_state

        if not updated_state.problem_description or not updated_state.problem_description.strip():
            result = AgentResult(
                agent_name=self.agent_name,
                case_id=updated_state.case_id,
                status=AgentStatus.FAILED,
                explanation="No problem description available for reasoning.",
                errors=["INSUFFICIENT_CASE_INFORMATION"]
            )
            return result, updated_state

        # Enrich with unique source_id and metadata
        source_id = "SRC_MTA_2021"
        authority = "Ministry of Housing and Urban Affairs"
        if category_str == "CONSUMER_DISPUTE":
            source_id = "SRC_CPA_2019"
            authority = "Department of Consumer Affairs"
        elif category_str == "SALARY_PF_GRIEVANCE":
            source_id = "SRC_PWA_1936"
            authority = "Ministry of Labour and Employment"

        matched_law["source_id"] = source_id
        matched_law["authority"] = authority
        matched_law["version"] = "1.0.0"
        matched_law["verified_date"] = "2026-07-28"

        # 2. Query Gemini for structured reasoning grounded ONLY in matched_law
        reasoning = None
        gemini_failed = False
        try:
            reasoning = await self.gemini_service.generate_legal_reasoning(
                problem_description=updated_state.problem_description,
                extracted_facts=updated_state.extracted_facts or {},
                verified_law=matched_law
            )
        except Exception:
            gemini_failed = True
            # Build local offline fallback reasoning
            reasoning = CitizenReasoningResult(
                legal_issue=f"General {category_str.replace('_', ' ').title()}",
                case_category=category_str,
                relevant_facts=list((updated_state.extracted_facts or {}).keys()),
                missing_information=matched_law.get("required_information", [])[:1],
                possible_routes=matched_law.get("possible_routes", []),
                explanation=f"Screening retrieved locally. Matches {matched_law.get('source_name')} under {matched_law.get('source_reference')}. Summary: {matched_law.get('summary')} Note: Processed via local offline fallback.",
                source_references=[source_id],
                human_review_required=True
            )

        # Validate returned source references (Gemini is not allowed to create arbitrary source IDs)
        valid_source_ids = [source_id]
        validated_refs = [ref for ref in reasoning.source_references if ref in valid_source_ids]
        if not validated_refs:
            validated_refs = valid_source_ids
        reasoning.source_references = validated_refs

        # 3. Update CaseState
        updated_state.verified_facts = reasoning.model_dump()
        updated_state.missing_information = reasoning.missing_information
        updated_state.human_review_required = reasoning.human_review_required

        # Add verified LegalSource referencing the source
        source_obj = LegalSource(
            source_name=matched_law.get("source_name"),
            document_title=matched_law.get("source_name"),
            court="Legislative Statute",
            date=matched_law.get("jurisdiction"),
            citation=matched_law.get("source_reference"),
            retrieved_text=matched_law.get("summary"),
            relevance_score=1.0
        )
        updated_state.legal_sources = [source_obj]

        # 4. Construct AgentResult
        explanation = reasoning.explanation
        if "INSUFFICIENT_VERIFIED_LEGAL_INFORMATION" in explanation:
            status = AgentStatus.FAILED
            errors = ["INSUFFICIENT_VERIFIED_LEGAL_INFORMATION"]
        else:
            status = AgentStatus.SUCCESS
            errors = []

        result = AgentResult(
            agent_name=self.agent_name,
            case_id=updated_state.case_id,
            status=status,
            data=reasoning.model_dump(),
            explanation=explanation,
            sources=[source_obj.model_dump()],
            missing_information=updated_state.missing_information,
            human_review_required=updated_state.human_review_required,
            errors=errors
        )

        return result, updated_state

    async def process_undertrial_case(self, case_state: CaseState) -> Tuple[AgentResult, CaseState]:
        """
        Undertrial mode: Validate CNR, retrieve record via CaseDataService, compare fields, flag discrepancies.
        """
        updated_state = case_state.model_copy(deep=True)

        # 1. Missing CNR Check
        if not updated_state.cnr:
            result = AgentResult(
                agent_name=self.agent_name,
                case_id=updated_state.case_id,
                status=AgentStatus.FAILED,
                explanation="No CNR provided for undertrial verification.",
                errors=["MORE_INFORMATION_REQUIRED"]
            )
            return result, updated_state

        # 2. CNR Format Validation
        if not validate_cnr_format(updated_state.cnr):
            result = AgentResult(
                agent_name=self.agent_name,
                case_id=updated_state.case_id,
                status=AgentStatus.FAILED,
                explanation=f"CNR format '{updated_state.cnr}' is invalid. Must be 16 alphanumeric characters.",
                errors=["INVALID_CNR"]
            )
            return result, updated_state

        # 3. Query CaseDataService
        try:
            retrieved_record = await self.case_data_service.get_case_by_cnr(updated_state.cnr)
        except CaseDataServiceError as cdse:
            result = AgentResult(
                agent_name=self.agent_name,
                case_id=updated_state.case_id,
                status=AgentStatus.FAILED,
                explanation=cdse.message,
                errors=[cdse.code]
            )
            return result, updated_state
        except Exception as e:
            result = AgentResult(
                agent_name=self.agent_name,
                case_id=updated_state.case_id,
                status=AgentStatus.FAILED,
                explanation=f"Verification provider encountered an error: {str(e)}",
                errors=["CASE_DATA_PROVIDER_ERROR"]
            )
            return result, updated_state

        # Case not found check
        if not retrieved_record:
            result = AgentResult(
                agent_name=self.agent_name,
                case_id=updated_state.case_id,
                status=AgentStatus.FAILED,
                explanation=f"Case Number Record (CNR) {updated_state.cnr} not found in the configured case-data provider.",
                errors=["CASE_NOT_FOUND_IN_CONFIGURED_PROVIDER"]
            )
            return result, updated_state

        # 4. Deterministic Fact Comparison via CaseVerificationService
        verif_res = self.verification_service.verify_case(updated_state, retrieved_record)
        discrepancies_list = verif_res.discrepancies
        missing_list = verif_res.missing_information
        descriptive_discrepancies = [
            f"{d.field} mismatch: user provided '{d.provided_value}', retrieved '{d.provider_value}'"
            for d in discrepancies_list if d.status == "MISMATCH"
        ]

        compare_fields = {
            "fir_number": updated_state.fir_number,
            "court": updated_state.court,
            "district": updated_state.district,
        }
        user_acts = updated_state.acts_sections or []

        # Copy provider record into verified_facts
        updated_state.verified_facts = retrieved_record
        updated_state.discrepancies = descriptive_discrepancies
        updated_state.missing_information = missing_list

        # Determine human review
        mismatches_count = sum(1 for d in discrepancies_list if d.status == "MISMATCH")
        updated_state.human_review_required = mismatches_count > 0

        # Create explanation summary
        matches = [d.field for d in discrepancies_list if d.status == "MATCH"]
        mismatches = [d.field for d in discrepancies_list if d.status == "MISMATCH"]

        # Call Gemini if available to write natural language summary
        explanation = ""
        if self.gemini_service.is_configured():
            try:
                explanation = await self.generate_undertrial_explanation(
                    user_data=compare_fields,
                    user_acts=user_acts,
                    provider_data=retrieved_record,
                    mismatches=descriptive_discrepancies
                )
            except Exception:
                explanation = ""

        if not explanation:
            explanation = (
                f"Verification completed. Matches: {', '.join(matches) if matches else 'None'}. "
                f"Discrepancies found: {', '.join(mismatches) if mismatches else 'None'}."
            )

        status_flag = AgentStatus.HUMAN_REVIEW_REQUIRED if updated_state.human_review_required else AgentStatus.SUCCESS

        result = AgentResult(
            agent_name=self.agent_name,
            case_id=updated_state.case_id,
            status=status_flag,
            data={
                "provider": verif_res.provider,
                "case_found": True,
                "verified_facts": retrieved_record,
                "discrepancies": [d.model_dump() for d in discrepancies_list],
                "missing_information": missing_list
            },
            explanation=explanation,
            missing_information=missing_list,
            human_review_required=updated_state.human_review_required
        )

        return result, updated_state

    async def generate_undertrial_explanation(
        self,
        user_data: dict,
        user_acts: List[str],
        provider_data: dict,
        mismatches: List[str]
    ) -> str:
        """Call Gemini via central service to explain matches and mismatches."""
        return await self.gemini_service.generate_undertrial_explanation(
            user_data=user_data,
            user_acts=user_acts,
            provider_data=provider_data,
            mismatches=mismatches
        )
