"""
Precedent Service
=================
Encapsulates logic to extract precedents from ranked documents.
"""

from typing import List
from app.schemas.case_state import Precedent
from app.services.knowledge_loader import RankedDocument


class PrecedentService:
    """Service to handle precedent mapping and extraction."""

    def to_precedent(self, ranked: RankedDocument) -> Precedent:
        raw = ranked.document.raw
        # Use year if judgment_date is missing
        date = raw.get("judgment_date") or raw.get("year") or ranked.document.date
        return Precedent(
            case_title=raw.get("case_title") or ranked.document.document_title or "Unknown Case",
            court=raw.get("court") or ranked.document.court,
            judgment_date=date,
            citation=raw.get("citation") or ranked.document.citation,
            summary=raw.get("summary") or "\n".join(ranked.document.text_chunks),
            relevance_score=ranked.relevance_score,
        )

    def extract_precedents(self, ranked_documents: List[RankedDocument]) -> List[Precedent]:
        return [self.to_precedent(item) for item in ranked_documents]
