"""
Recommendation Service
======================
Generates recommended actions and next steps.
"""

from typing import List, Tuple
from app.core.enums import CaseReadiness, PriorityLevel
from app.schemas.case_state import CaseState

class RecommendationService:
    def generate_recommendations(
        self,
        case_state: CaseState,
        missing_documents: List[str],
        legal_aid_required: bool,
        escalation_required: bool
    ) -> Tuple[List[str], str]:
        """
        Generate ordered action steps and a single next_step.
        """
        actions = []

        if escalation_required:
            actions.append("Contact emergency services or urgent legal aid immediately.")

        if missing_documents:
            doc_str = ", ".join(missing_documents)
            actions.append(f"Upload or provide missing documents: {doc_str}.")

        if legal_aid_required and not escalation_required:
            actions.append("Contact Legal Aid for professional review.")

        category_actions = self._get_category_actions(case_state)
        actions.extend(category_actions)

        if not actions:
            actions.append("Review the legal summary for general guidance.")

        # Assign order numbers to actions
        ordered_actions = [f"{i+1}. {action}" for i, action in enumerate(actions)]

        # Determine next step
        if escalation_required:
            next_step = "Seek urgent legal aid or police assistance."
        elif missing_documents:
            next_step = f"Upload missing document(s): {missing_documents[0]}."
        elif legal_aid_required:
            next_step = "Contact Legal Aid."
        elif category_actions:
            next_step = category_actions[0]
        else:
            next_step = "Wait for further instructions."

        return ordered_actions, next_step

    def _get_category_actions(self, case_state: CaseState) -> List[str]:
        actions = []
        category = case_state.case_category
        workflow = case_state.workflow_type

        if workflow == "UNDERTRIAL" or category == "UNDERTRIAL_SUPPORT":
            actions.append("Check case status online or with court clerk.")
            actions.append("Prepare for the next hearing date.")
            return actions

        if category == "CONSUMER_DISPUTE":
            actions.append("Prepare a formal consumer complaint.")
            actions.append("Send a legal notice to the opposing party.")
            return actions

        if category == "RENTAL_DISPUTE":
            actions.append("Communicate formally with the landlord/tenant.")
            actions.append("Keep evidence of all communications safely.")
            return actions
            
        if category == "RTI_ASSISTANCE":
            actions.append("Submit an RTI appeal if the deadline is approaching.")
            return actions

        return actions
