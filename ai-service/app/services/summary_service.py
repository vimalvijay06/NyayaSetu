"""
Summary Service
===============
Generates grounded summaries from retrieved legal sources and precedents.
"""

from typing import List, Optional
from app.schemas.case_state import LegalSource, Precedent

NO_VERIFIED_SOURCE_FOUND = "NO_VERIFIED_SOURCE_FOUND"


class SummaryService:
    """Service to generate grounded summaries."""

    def generate_summary(
        self,
        legal_sources: List[LegalSource],
        precedents: List[Precedent],
        guidelines: List[LegalSource],
        query_category: Optional[str],
    ) -> str:
        """
        Generate a grounded summary from retrieved sources.

        Must include Applicable law, Reasoning, Relevant principles, and Important notes.
        """
        if not legal_sources and not precedents and not guidelines:
            return NO_VERIFIED_SOURCE_FOUND

        parts: List[str] = []

        # Applicable law
        if legal_sources:
            statute_names = {
                source.source_name for source in legal_sources if source.source_name
            }
            if statute_names:
                parts.append(
                    f"**Applicable Law**: {', '.join(sorted(statute_names))}."
                )

        # Relevant principles (from precedents)
        if precedents:
            case_titles = [
                precedent.case_title for precedent in precedents if precedent.case_title
            ]
            if case_titles:
                parts.append(
                    f"**Relevant Principles**: Precedents such as {'; '.join(case_titles[:3])} apply here."
                )

        # Important notes / Reasoning (from guidelines or general reasoning)
        if guidelines:
            guideline_names = {
                source.source_name for source in guidelines if source.source_name
            }
            if guideline_names:
                parts.append(
                    f"**Important Notes**: Applicable procedural guidance includes {', '.join(sorted(guideline_names))}."
                )

        if query_category:
            parts.append(f"**Reasoning**: Research category is {query_category.replace('_', ' ').title()}, ensuring relevant mapping to statutory provisions.")

        return "\n\n".join(parts)
