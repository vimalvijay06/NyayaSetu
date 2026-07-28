"""
MEMBER 2 — AGENT 6: SMART AUTO-DRAFT AGENT
==========================================
Owner: MEMBER 2
File: ai-service/app/agents/member2/smart_auto_draft_agent.py

Responsibility:
Generate professional legal drafts using verified facts, precedents, and recommendations.
Inserts placeholders when required information is missing.
"""

import logging
from typing import Optional, Tuple
from uuid import uuid4
from datetime import datetime, timezone

from app.core.constants import AGENT_AUTO_DRAFT
from app.core.enums import AgentStatus, DraftType
from app.schemas.agent_result import AgentResult
from app.schemas.case_state import CaseState, DraftDocument
from app.services.draft_service import DraftService

logger = logging.getLogger(__name__)

class SmartAutoDraftAgent:
    """Agent 6: Smart Auto-Draft Agent."""

    def __init__(
        self,
        draft_service: Optional[DraftService] = None,
    ) -> None:
        self.agent_name = AGENT_AUTO_DRAFT
        self.draft_service = draft_service or DraftService()

    async def process(self, case_state: CaseState) -> Tuple[AgentResult, CaseState]:
        """Pipeline entry point — delegates to run()."""
        return await self.run(case_state)

    def validate_case(self, case_state: CaseState) -> bool:
        """Validates if the case has the minimum required data to draft anything."""
        if not case_state.problem_description and not case_state.verified_facts:
            return False
        return True

    def identify_document_type(self, case_state: CaseState) -> DraftType:
        """Identifies the required draft type."""
        return self.draft_service.determine_draft_type(case_state)

    def generate_disclaimer(self) -> str:
        """Generates the mandatory legal disclaimer."""
        return "This document is AI-assisted and must be reviewed by a qualified legal professional before official submission."

    async def run(self, case_state: CaseState) -> Tuple[AgentResult, CaseState]:
        """Execute drafting logic and return AgentResult with updated CaseState."""
        logger.info(f"[{self.agent_name}] Received request for case_id: {case_state.case_id}")
        
        updated_state = case_state.model_copy(deep=True)

        try:
            if not self.validate_case(updated_state):
                logger.warning(f"[{self.agent_name}] Validation failed for case_id: {updated_state.case_id}")
                result = AgentResult(
                    agent_name=self.agent_name,
                    case_id=updated_state.case_id,
                    status=AgentStatus.FAILED,
                    explanation="Missing facts. Cannot generate draft.",
                    human_review_required=True,
                    errors=["Missing facts or problem description."]
                )
                return result, updated_state

            draft_type = self.identify_document_type(updated_state)
            title = self.draft_service.generate_title(draft_type, updated_state)
            disclaimer = self.generate_disclaimer()
            
            # Generate the draft
            content = self.draft_service.generate_draft(updated_state, draft_type, format_type="markdown")

            # Create DraftDocument schema object
            draft_doc = DraftDocument(
                draft_id=str(uuid4()),
                draft_type=draft_type.value,
                title=title,
                content=content,
                language="en", # Default english, future Tamil
                disclaimer=disclaimer,
                is_reviewed=False, # Flags that requires_lawyer_review
                created_at=datetime.now(timezone.utc)
            )

            if updated_state.drafts is None:
                updated_state.drafts = []
            updated_state.drafts.append(draft_doc)

            result = AgentResult(
                agent_name=self.agent_name,
                case_id=updated_state.case_id,
                status=AgentStatus.SUCCESS,
                data={
                    "draft_id": draft_doc.draft_id,
                    "draft_type": draft_doc.draft_type,
                    "title": draft_doc.title,
                    "requires_lawyer_review": True
                },
                explanation=f"Successfully generated draft of type {draft_type.value}",
                human_review_required=True,
                errors=None
            )

            logger.info(f"[{self.agent_name}] Draft generated successfully for case_id: {updated_state.case_id}")
            return result, updated_state

        except Exception as e:
            logger.error(f"[{self.agent_name}] Error during drafting: {str(e)}", exc_info=True)
            result = AgentResult(
                agent_name=self.agent_name,
                case_id=updated_state.case_id,
                status=AgentStatus.FAILED,
                explanation="An unexpected error occurred during draft generation.",
                human_review_required=True,
                errors=[str(e)],
            )
            return result, updated_state
