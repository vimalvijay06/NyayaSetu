"""
NyayaSetu AI Service — Legal Source Schema
===========================================
Schemas for verified legal provisions, statutes, and judgments.
"""

from typing import Optional
from datetime import date
from pydantic import BaseModel


class LegalSourceItem(BaseModel):
    """Source-grounded legal material metadata."""
    source_id: str
    source_name: str
    document_title: str
    court: Optional[str] = None
    published_date: Optional[date] = None
    citation: Optional[str] = None
    retrieved_text: str
    relevance_score: float = 0.0
