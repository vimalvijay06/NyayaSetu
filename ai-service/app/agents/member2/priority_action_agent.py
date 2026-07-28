"""
MEMBER 2 — AGENT 5: PRIORITY & ACTION INTELLIGENCE AGENT
========================================================
Owner: MEMBER 2
File: ai-service/app/agents/member2/priority_action_agent.py

Responsibility:
Analyze CaseState from Agent 4 to determine priority, case readiness, 
missing documents, recommended actions, and escalation requirements.

CRITICAL RULES:
- Do NOT predict court judgments.
- Do NOT predict winning probability.
- Do NOT generate legal advice.
- Do NOT replace lawyers.
- Do NOT modify Agent 4 outputs.
"""

import logging
from typing import Optional, Tuple

from app.core.constants import AGENT_PRIORITY_ACTION
from app.core.enums import AgentStatus
from app.schemas.agent_result import AgentResult
from app.schemas.case_state import CaseState
from app.services.document_checker import DocumentCheckerService
from app.services.priority_service import PriorityService
from app.services.readiness_service import ReadinessService
from app.services.recommendation_service import RecommendationService

logger = logging.getLogger(__name__)

class PriorityActionAgent:
    """Agent 5: Priority & Action Intelligence."""

    def __init__(
        self,
        document_checker: Optional[DocumentCheckerService] = None,
        priority_service: Optional[PriorityService] = None,
        readiness_service: Optional[ReadinessService] = None,
        recommendation_service: Optional[RecommendationService] = None,
    ) -> None:
        self.agent_name = AGENT_PRIORITY_ACTION
        self.document_checker = document_checker or DocumentCheckerService()
        self.priority_service = priority_service or PriorityService()
        self.readiness_service = readiness_service or ReadinessService()
        self.recommendation_service = recommendation_service or RecommendationService()

    async def process(self, case_state: CaseState) -> Tuple[AgentResult, CaseState]:
        """Pipeline entry point — delegates to run()."""
        return await self.run(case_state)

    async def run(self, case_state: CaseState) -> Tuple[AgentResult, CaseState]:
        """Execute priority & action logic and return AgentResult with updated CaseState."""
        logger.info(f"[{self.agent_name}] Received request for case_id: {case_state.case_id}")
        
        # Deep copy so we don't mutate input
        updated_state = case_state.model_copy(deep=True)

        try:
            missing_documents = self.document_checker.find_missing_documents(updated_state)
            priority_level = self.priority_service.evaluate_priority(updated_state)
            escalation = self.priority_service.evaluate_escalation(updated_state, priority_level)
            
            readiness = self.readiness_service.evaluate_readiness(updated_state, missing_documents)
            legal_aid = self.readiness_service.evaluate_legal_aid(updated_state, readiness)
            
            actions, next_step = self.recommendation_service.generate_recommendations(
                case_state=updated_state,
                missing_documents=missing_documents,
                legal_aid_required=legal_aid,
                escalation_required=escalation
            )

            # Assign values
            updated_state.priority_level = priority_level
            updated_state.case_readiness = readiness
            updated_state.missing_documents = missing_documents or None
            updated_state.recommended_actions = actions or None
            updated_state.legal_aid_required = legal_aid
            updated_state.escalation_required = escalation
            updated_state.next_step = next_step
            
            if escalation or legal_aid or missing_documents:
                updated_state.human_review_required = True

            result = AgentResult(
                agent_name=self.agent_name,
                case_id=updated_state.case_id,
                status=AgentStatus.SUCCESS,
                data={
                    "priority_level": priority_level.value,
                    "case_readiness": readiness.value,
                    "missing_documents": missing_documents,
                    "legal_aid_required": legal_aid,
                    "escalation_required": escalation,
                    "next_step": next_step,
                    "recommended_actions": actions,
                },
                explanation="Priority, readiness, and actions have been evaluated successfully.",
                missing_information=missing_documents or None,
                human_review_required=updated_state.human_review_required,
                errors=None
            )

            logger.info(f"[{self.agent_name}] Processed successfully. Priority: {priority_level.value}")
            return result, updated_state

        except Exception as e:
            logger.error(f"[{self.agent_name}] Error during processing: {str(e)}", exc_info=True)
            result = AgentResult(
                agent_name=self.agent_name,
                case_id=updated_state.case_id,
                status=AgentStatus.ERROR,
                explanation="An unexpected error occurred during priority evaluation.",
                human_review_required=True,
                errors=[str(e)],
            )
            return result, updated_state
