"""
Draft Service for Agent 6
=========================
Orchestrates template selection, placeholder generation, and document formatting.
"""

from typing import Dict, Any, List
from app.core.enums import CaseCategory, DraftType, WorkflowType
from app.schemas.case_state import CaseState
from app.services.template_service import TemplateService
from app.services.placeholder_service import PlaceholderService
from app.services.document_formatter import DocumentFormatter

class DraftService:
    def __init__(
        self,
        template_service: TemplateService = None,
        placeholder_service: PlaceholderService = None,
        formatter: DocumentFormatter = None
    ):
        self.template_service = template_service or TemplateService()
        self.placeholder_service = placeholder_service or PlaceholderService()
        self.formatter = formatter or DocumentFormatter()

    def determine_draft_type(self, case_state: CaseState) -> DraftType:
        """Determines the most appropriate DraftType based on workflow and category."""
        if case_state.workflow_type == WorkflowType.UNDERTRIAL.value:
            if case_state.case_type and "bail" in case_state.case_type.lower():
                return DraftType.DRAFT_APPLICATION
            return DraftType.CASE_BRIEF
            
        category = case_state.case_category
        if category == CaseCategory.CONSUMER_DISPUTE.value:
            return DraftType.CONSUMER_COMPLAINT
        elif category == CaseCategory.RENTAL_DISPUTE.value:
            return DraftType.LEGAL_NOTICE_DRAFT
        elif category == CaseCategory.RTI_ASSISTANCE.value:
            return DraftType.RTI_DRAFT
        elif category in [CaseCategory.SALARY_PF_GRIEVANCE.value, CaseCategory.ELDERLY_SUPPORT.value]:
            return DraftType.REPRESENTATION
            
        return DraftType.OTHER

    def generate_title(self, draft_type: DraftType, case_state: CaseState) -> str:
        """Generates a contextual title."""
        base = draft_type.value.replace("_", " ").title()
        if case_state.case_category:
            cat_str = case_state.case_category if isinstance(case_state.case_category, str) else case_state.case_category.value
            return f"{base} - {cat_str.replace('_', ' ').title()}"
        return base

    def prepare_context(self, case_state: CaseState, draft_type: DraftType) -> Dict[str, Any]:
        """Prepares the context dictionary for the formatter."""
        
        # Facts & Placeholders
        facts_lines = []
        if case_state.problem_description:
            facts_lines.append(case_state.problem_description)
            
        doc_placeholders = self.placeholder_service.generate_document_placeholders(
            case_state.missing_documents or []
        )
        if doc_placeholders:
            facts_lines.append("\n**Pending Documents to Attach:**")
            facts_lines.append(doc_placeholders)
            
        info_placeholders = self.placeholder_service.generate_info_placeholders(
            case_state.missing_information or []
        )
        if info_placeholders:
            facts_lines.append("\n**Pending Information:**")
            facts_lines.append(info_placeholders)
            
        facts_str = "\n".join(facts_lines) if facts_lines else "Facts not provided."
        
        # Legal Background
        legal_lines = []
        if case_state.legal_sources:
            legal_lines.append("Based on the following statutory provisions:")
            for src in case_state.legal_sources:
                legal_lines.append(f"- {src.document_title or src.source_name}")
        
        if case_state.precedents:
            legal_lines.append("\nRelevant Precedents:")
            for p in case_state.precedents:
                legal_lines.append(f"- {p.case_title} ({p.court})")
                
        legal_bg_str = "\n".join(legal_lines) if legal_lines else "No specific legal provisions identified."
        
        # Actions
        actions_str = "No specific action defined."
        if case_state.recommended_actions:
            actions_str = "\n".join(case_state.recommended_actions)

        # Disclaimer
        disclaimer = "This document is AI-assisted and must be reviewed by a qualified legal professional before official submission."
            
        return {
            "title": self.generate_title(draft_type, case_state),
            "reference": case_state.case_id,
            "facts": facts_str,
            "legal_background": legal_bg_str,
            "requested_action": actions_str,
            "closing": "Sincerely,\n[Signature/Name]",
            "disclaimer": disclaimer
        }

    def generate_draft(self, case_state: CaseState, draft_type: DraftType, format_type: str = "markdown") -> str:
        """Executes the formatting."""
        template = self.template_service.get_template(draft_type)
        context = self.prepare_context(case_state, draft_type)
        
        if format_type == "plain_text":
            return self.formatter.format_plain_text(template, context)
        
        # Default to markdown
        return self.formatter.format_markdown(template, context)
