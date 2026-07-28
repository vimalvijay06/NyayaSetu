"""
Document Formatter Service for Agent 6
======================================
Populates template blocks and manages output formatting.
"""

from typing import Dict, Any

class DocumentFormatter:
    def format_markdown(self, template: str, context: Dict[str, Any]) -> str:
        """
        Populates the markdown template with context data.
        """
        return template.format(
            title=context.get("title", "Untitled Document"),
            reference=context.get("reference", "N/A"),
            facts=context.get("facts", "No facts provided."),
            legal_background=context.get("legal_background", "No legal background available."),
            requested_action=context.get("requested_action", "No specific action requested."),
            closing=context.get("closing", "Sincerely,"),
            disclaimer=context.get("disclaimer", "")
        )

    def format_plain_text(self, template: str, context: Dict[str, Any]) -> str:
        """
        Populates template and strips out markdown specific formatting.
        For simplicity in this implementation, it behaves similarly to markdown 
        but removes hash symbols.
        """
        md_text = self.format_markdown(template, context)
        plain_text = md_text.replace("#", "").replace("**", "")
        return plain_text

    def format_pdf(self, template: str, context: Dict[str, Any]) -> bytes:
        """Placeholder for future PDF generation."""
        raise NotImplementedError("PDF formatting is not yet implemented.")

    def format_docx(self, template: str, context: Dict[str, Any]) -> bytes:
        """Placeholder for future DOCX generation."""
        raise NotImplementedError("DOCX formatting is not yet implemented.")
