"""
Knowledge Loader Service
========================
Handles loading verified JSON documents from the filesystem.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

class KnowledgeDocument(BaseModel):
    """Normalised document loaded from the knowledge base."""

    doc_id: str
    doc_type: str
    source_name: Optional[str] = None
    document_title: Optional[str] = None
    court: Optional[str] = None
    date: Optional[str] = None
    citation: Optional[str] = None
    category: Optional[str] = None
    keywords: List[str] = Field(default_factory=list)
    text_chunks: List[str] = Field(default_factory=list)
    raw: Dict[str, Any] = Field(default_factory=dict)


class RankedDocument(BaseModel):
    """Document with a relevance score from retrieval ranking."""

    document: KnowledgeDocument
    relevance_score: float


class KnowledgeLoader:
    """Service to load JSON documents from knowledge base directory."""

    def __init__(self, knowledge_base_path: Optional[Path] = None) -> None:
        self.knowledge_base_path = knowledge_base_path or (
            Path(__file__).resolve().parent.parent / "knowledge"
        )
        self._loaded_documents: List[KnowledgeDocument] = []

    def load_documents(self) -> List[KnowledgeDocument]:
        """Load verified JSON documents from the knowledge base."""
        if self._loaded_documents:
            return self._loaded_documents

        documents: List[KnowledgeDocument] = []
        documents.extend(self._load_law_documents())
        documents.extend(self._load_judgment_documents())
        documents.extend(self._load_guideline_documents())
        self._loaded_documents = documents
        return documents

    def _load_law_documents(self) -> List[KnowledgeDocument]:
        laws_dir = self.knowledge_base_path / "laws"
        documents: List[KnowledgeDocument] = []
        if not laws_dir.exists():
            return documents

        for file_path in sorted(laws_dir.glob("*.json")):
            payload = self._read_json(file_path)
            if not payload:
                continue
            chunks = [
                f"{section.get('section', 'Provision')}: {section.get('text', '')}"
                for section in payload.get("sections", [])
            ]
            documents.append(
                KnowledgeDocument(
                    doc_id=payload.get("source_id", file_path.stem),
                    doc_type="law",
                    source_name=payload.get("source_name"),
                    document_title=payload.get("document_title"),
                    court=payload.get("court"),
                    date=payload.get("date"),
                    citation=payload.get("citation"),
                    category=payload.get("category"),
                    keywords=payload.get("keywords", []),
                    text_chunks=chunks,
                    raw=payload,
                )
            )
        return documents

    def _load_judgment_documents(self) -> List[KnowledgeDocument]:
        judgments_dir = self.knowledge_base_path / "judgments"
        documents: List[KnowledgeDocument] = []
        if not judgments_dir.exists():
            return documents

        for file_path in sorted(judgments_dir.glob("*.json")):
            payload = self._read_json(file_path)
            if not payload:
                continue

            entries = payload if isinstance(payload, list) else [payload]
            for index, entry in enumerate(entries):
                principle = entry.get("legal_principle", "")
                summary = entry.get("summary", "")
                chunk = f"Legal Principle: {principle}\nSummary: {summary}"
                documents.append(
                    KnowledgeDocument(
                        doc_id=f"{file_path.stem}_{index}",
                        doc_type="judgment",
                        source_name=entry.get("case_title"),
                        document_title=entry.get("case_title"),
                        court=entry.get("court"),
                        date=entry.get("judgment_date") or entry.get("year"),
                        citation=entry.get("citation"),
                        category=entry.get("category"),
                        keywords=entry.get("keywords", []),
                        text_chunks=[chunk],
                        raw=entry,
                    )
                )
        return documents

    def _load_guideline_documents(self) -> List[KnowledgeDocument]:
        guidelines_dir = self.knowledge_base_path / "legal_aid"
        documents: List[KnowledgeDocument] = []
        if not guidelines_dir.exists():
            return documents

        for file_path in sorted(guidelines_dir.glob("*.json")):
            payload = self._read_json(file_path)
            if not payload:
                continue
            text = payload.get("text", "")
            documents.append(
                KnowledgeDocument(
                    doc_id=payload.get("source_id", file_path.stem),
                    doc_type="guideline",
                    source_name=payload.get("source_name"),
                    document_title=payload.get("document_title"),
                    category=payload.get("category"),
                    keywords=payload.get("keywords", []),
                    text_chunks=[text] if text else [],
                    raw=payload,
                )
            )
        return documents

    def _read_json(self, file_path: Path) -> Any:
        try:
            with file_path.open(encoding="utf-8") as handle:
                return json.load(handle)
        except (OSError, json.JSONDecodeError):
            return None
