"""
Legal RAG Service Placeholder
=============================
Future RAG pipeline integration (ChromaDB + Gemini) for source-grounded legal retrieval.
"""

from typing import List
from app.schemas.case_state import LegalSource


class LegalRAGService:
    """Service wrapper for ChromaDB vector search and retrieval."""

    async def query_knowledge_base(self, query: str, top_k: int = 3) -> List[LegalSource]:
        return [
            LegalSource(
                source_name="Verified Statutory Code",
                document_title="Legal Code Reference",
                retrieved_text="RAG retriever placeholder content.",
                relevance_score=0.9
            )
        ]
