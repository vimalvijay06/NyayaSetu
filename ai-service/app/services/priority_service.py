"""
Priority Service
================
Evaluates priority level and escalation required for a given case.
"""

from typing import Tuple
from app.core.enums import CaseCategory, PriorityLevel
from app.schemas.case_state import CaseState

class PriorityService:
    def evaluate_priority(self, case_state: CaseState) -> PriorityLevel:
        """Evaluate PriorityLevel based on category and facts."""
        high_priority_keywords = ["hearing", "custody", "domestic violence", "fraud in progress", "emergency", "child protection"]
        low_priority_keywords = ["contract review", "general legal guidance", "awareness"]
        
        desc = (case_state.problem_description or "").lower()
        facts_str = str(case_state.verified_facts).lower()
        combined_text = f"{desc} {facts_str}"

        # Evaluate Keywords
        for kw in high_priority_keywords:
            if kw in combined_text:
                return PriorityLevel.HIGH

        for kw in low_priority_keywords:
            if kw in combined_text:
                return PriorityLevel.LOW

        category = case_state.case_category
        
        if category in {
            CaseCategory.CONSUMER_DISPUTE, 
            CaseCategory.SALARY_PF_GRIEVANCE, 
            CaseCategory.RTI_ASSISTANCE,
            CaseCategory.RENTAL_DISPUTE
        }:
            return PriorityLevel.MEDIUM

        if category == CaseCategory.AGREEMENT_REVIEW:
            return PriorityLevel.LOW

        if category == CaseCategory.UNDERTRIAL_SUPPORT:
            if case_state.case_status and "hearing" in case_state.case_status.lower():
                return PriorityLevel.HIGH
            return PriorityLevel.MEDIUM

        return PriorityLevel.LOW

    def evaluate_escalation(self, case_state: CaseState, priority: PriorityLevel) -> bool:
        """Determine if escalation is required based on urgency/priority."""
        if priority == PriorityLevel.HIGH:
            desc = (case_state.problem_description or "").lower()
            escalation_keywords = ["police", "urgent", "emergency", "deadline", "immediate"]
            if any(kw in desc for kw in escalation_keywords):
                return True
            if case_state.workflow_type == "UNDERTRIAL" and "bail" in desc:
                return True

        return False
