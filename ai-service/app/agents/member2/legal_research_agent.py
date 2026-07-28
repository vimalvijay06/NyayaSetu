"""
MEMBER 2 — AGENT 4: LEGAL RESEARCH & PRECEDENT AGENT
=====================================================
Owner: MEMBER 2
File: ai-service/app/agents/member2/legal_research_agent.py

Responsibility:
Retrieve verified legal material (Laws, Legal Provisions, Judgments, Legal guidance).

CRITICAL RULES:
- Never invent laws, judgments, or citations.
- If no verified source is found, return NO_VERIFIED_SOURCE_FOUND.
- Confidence is based on retrieval quality only, not case outcome prediction.
- Never crash.
"""

from __future__ import annotations

import logging
from typing import List, Optional, Tuple

from pydantic import BaseModel, Field

from app.core.constants import AGENT_LEGAL_RESEARCH, INSUFFICIENT_VERIFIED_SOURCES
from app.core.enums import AgentStatus, CaseCategory, WorkflowType
from app.schemas.agent_result import AgentResult
from app.schemas.case_state import CaseState, LegalSource, Precedent
from app.services.legal_rag_service import LegalRAGService
from app.services.summary_service import SummaryService, NO_VERIFIED_SOURCE_FOUND

logger = logging.getLogger(__name__)

CONFIDENCE_HIGH = "HIGH"
CONFIDENCE_MEDIUM = "MEDIUM"
CONFIDENCE_LOW = "LOW"


class ResearchQuery(BaseModel):
    """Structured search query derived from CaseState."""

    text: str
    category: Optional[str] = None
    court: Optional[str] = None
    acts_sections: List[str] = Field(default_factory=list)


class LegalResearchAgent:
    """
    Agent 4: Legal Research & Precedent Agent.

    Retrieves source-grounded legal material via LegalRAGService.
    """

    def __init__(
        self,
        rag_service: Optional[LegalRAGService] = None,
        summary_service: Optional[SummaryService] = None,
    ) -> None:
        self.agent_name = AGENT_LEGAL_RESEARCH
        self.rag_service = rag_service or LegalRAGService()
        self.summary_service = summary_service or SummaryService()

    async def process(self, case_state: CaseState) -> Tuple[AgentResult, CaseState]:
        """Pipeline entry point — delegates to run()."""
        return await self.run(case_state)

    async def run(self, case_state: CaseState) -> Tuple[AgentResult, CaseState]:
        """Execute legal research and return AgentResult with updated CaseState."""
        logger.info(f"[{self.agent_name}] Received request for case_id: {case_state.case_id}")
        updated_state = case_state.model_copy(deep=True)

        try:
            query = self._build_query(updated_state)
            logger.info(f"[{self.agent_name}] Built query for category: {query.category}")

            laws = await self.search_laws(query)
            precedents = await self.search_judgments(query)
            guidelines = await self.search_guidelines(query)

            legal_sources = self._merge_sources(laws, guidelines)
            missing_sources = self._identify_missing_sources(
                legal_sources, precedents, guidelines, query
            )
            confidence = self._compute_confidence(legal_sources, precedents)
            summary = self.summary_service.generate_summary(
                legal_sources=legal_sources,
                precedents=precedents,
                guidelines=guidelines,
                query_category=query.category,
            )

            updated_state.legal_sources = legal_sources or None
            updated_state.precedents = precedents or None

            has_verified_sources = bool(legal_sources or precedents or guidelines)
            status = AgentStatus.SUCCESS if has_verified_sources else AgentStatus.PARTIAL

            logger.info(f"[{self.agent_name}] Found sources: Laws={len(laws)}, Precedents={len(precedents)}, Guidelines={len(guidelines)}")

            result = AgentResult(
                agent_name=self.agent_name,
                case_id=updated_state.case_id,
                status=status,
                data={
                    "legal_sources": [source.model_dump() for source in legal_sources],
                    "precedents": [precedent.model_dump() for precedent in precedents],
                    "summary": summary,
                    "confidence": confidence,
                    "missing_sources": missing_sources,
                    "sources_count": len(legal_sources),
                    "precedents_count": len(precedents),
                    "guidelines_count": len(guidelines),
                },
                explanation=summary,
                sources=legal_sources,
                missing_information=missing_sources or None,
                human_review_required=not has_verified_sources,
                errors=[INSUFFICIENT_VERIFIED_SOURCES] if not has_verified_sources else None,
            )

            logger.info(f"[{self.agent_name}] Summary generated successfully.")
            return result, updated_state

        except Exception as e:
            logger.error(f"[{self.agent_name}] Error during processing: {str(e)}", exc_info=True)
            result = AgentResult(
                agent_name=self.agent_name,
                case_id=updated_state.case_id,
                status=AgentStatus.ERROR,
                data={
                    "legal_sources": [],
                    "precedents": [],
                    "summary": NO_VERIFIED_SOURCE_FOUND,
                    "confidence": CONFIDENCE_LOW,
                    "missing_sources": ["statutory_provisions", "precedents"],
                    "sources_count": 0,
                    "precedents_count": 0,
                    "guidelines_count": 0,
                },
                explanation="An unexpected error occurred during legal research.",
                human_review_required=True,
                errors=[str(e)],
            )
            return result, updated_state

    async def search_laws(self, query: ResearchQuery) -> List[LegalSource]:
        """Retrieve verified statutory provisions."""
        return await self.rag_service.search_laws(
            query=query.text,
            category=query.category,
            top_k=3,
        )

    async def search_judgments(self, query: ResearchQuery) -> List[Precedent]:
        """Retrieve verified judgments as structured precedents."""
        return await self.rag_service.search_judgments(
            query=query.text,
            category=query.category,
            court=query.court,
            top_k=3,
        )

    async def search_guidelines(self, query: ResearchQuery) -> List[LegalSource]:
        """Retrieve verified legal-aid and procedural guidelines."""
        return await self.rag_service.search_guidelines(
            query=query.text,
            category=query.category,
            top_k=2,
        )

    def _build_query(self, case_state: CaseState) -> ResearchQuery:
        """Build a search query from verified CaseState fields."""
        parts: List[str] = []

        if case_state.problem_description:
            parts.append(case_state.problem_description)

        if case_state.case_category:
            parts.append(str(case_state.case_category).replace("_", " "))

        verified = case_state.verified_facts or {}
        if isinstance(verified, dict):
            for key, value in verified.items():
                if isinstance(value, (str, int, float)):
                    parts.append(str(value))
                elif isinstance(value, dict):
                    parts.extend(str(v) for v in value.values() if v)

        if case_state.acts_sections:
            parts.extend(case_state.acts_sections)

        if case_state.case_type:
            parts.append(case_state.case_type)

        if case_state.case_status:
            parts.append(case_state.case_status)

        category = self._resolve_category(case_state)
        court = case_state.court

        return ResearchQuery(
            text=" ".join(parts) if parts else category or "legal research",
            category=category,
            court=court,
            acts_sections=list(case_state.acts_sections or []),
        )

    def _resolve_category(self, case_state: CaseState) -> Optional[str]:
        """Map workflow and case category to knowledge-base category."""
        if case_state.workflow_type == WorkflowType.UNDERTRIAL:
            return CaseCategory.UNDERTRIAL_SUPPORT.value

        if case_state.case_category:
            return str(case_state.case_category)

        return None

    def _merge_sources(
        self,
        laws: List[LegalSource],
        guidelines: List[LegalSource],
    ) -> List[LegalSource]:
        """Combine law and guideline sources, deduplicated by source name."""
        seen: set[str] = set()
        merged: List[LegalSource] = []

        for source in laws + guidelines:
            key = source.source_name or source.document_title or ""
            if key and key in seen:
                continue
            if key:
                seen.add(key)
            merged.append(source)

        merged.sort(key=lambda item: item.relevance_score or 0.0, reverse=True)
        return merged

    def _identify_missing_sources(
        self,
        legal_sources: List[LegalSource],
        precedents: List[Precedent],
        guidelines: List[LegalSource],
        query: ResearchQuery,
    ) -> List[str]:
        """Identify categories where no verified source was retrieved."""
        missing: List[str] = []

        if not legal_sources:
            missing.append("statutory_provisions")

        if not precedents:
            missing.append("precedents")

        if query.category in {
            CaseCategory.RTI_ASSISTANCE.value,
            CaseCategory.UNDERTRIAL_SUPPORT.value,
        } and not guidelines:
            missing.append("procedural_guidelines")

        return missing

    def _compute_confidence(
        self,
        legal_sources: List[LegalSource],
        precedents: List[Precedent],
    ) -> str:
        """Compute confidence from retrieval quality scores only."""
        scores = [
            source.relevance_score
            for source in legal_sources
            if source.relevance_score is not None
        ]
        scores.extend(
            precedent.relevance_score
            for precedent in precedents
            if precedent.relevance_score is not None
        )

        if not scores:
            return CONFIDENCE_LOW

        average_score = sum(scores) / len(scores)
        source_count = len(legal_sources) + len(precedents)

        if average_score >= 0.7 and source_count >= 2:
            return CONFIDENCE_HIGH
        if average_score >= 0.5 or source_count >= 1:
            return CONFIDENCE_MEDIUM
        return CONFIDENCE_LOW
