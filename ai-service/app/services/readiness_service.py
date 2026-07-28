"""
Readiness Service
=================
Evaluates case readiness and legal aid requirements.
"""

from typing import List, Tuple
from app.core.enums import CaseReadiness
from app.schemas.case_state import CaseState

class ReadinessService:
    def evaluate_readiness(
        self, 
        case_state: CaseState, 
        missing_documents: List[str]
    ) -> CaseReadiness:
        """Determine whether the case has sufficient information to proceed."""
        has_facts = bool(case_state.verified_facts)
        has_docs = bool(case_state.documents)
        has_missing = bool(missing_documents)

        if not has_facts and not has_docs:
            return CaseReadiness.NOT_READY

        if has_missing:
            if has_facts or has_docs:
                return CaseReadiness.PARTIALLY_READY
            return CaseReadiness.NOT_READY

        return CaseReadiness.READY

    def evaluate_legal_aid(self, case_state: CaseState, readiness: CaseReadiness) -> bool:
        """Determine whether human/legal aid review is needed."""
        if case_state.workflow_type == "UNDERTRIAL":
            return True

        if not case_state.legal_sources and not case_state.precedents:
            return True
            
        desc = (case_state.problem_description or "").lower()
        if "court" in desc or "police" in desc or "legal aid" in desc or "lawyer" in desc:
            return True

        return False
