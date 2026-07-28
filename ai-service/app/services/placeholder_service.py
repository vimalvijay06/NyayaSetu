"""
Placeholder Service for Agent 6
===============================
Dynamically generates placeholders based on missing documents and information.
"""

from typing import List

class PlaceholderService:
    def generate_document_placeholders(self, missing_documents: List[str]) -> str:
        """
        Generates bracketed placeholders for missing documents.
        e.g., [Upload Rental Agreement]
        """
        if not missing_documents:
            return ""
        
        placeholders = []
        for doc in missing_documents:
            doc_lower = doc.lower()
            if "fir" in doc_lower or "charge sheet" in doc_lower or "court order" in doc_lower or "receipt" in doc_lower:
                placeholders.append(f"[Attach {doc}]")
            else:
                placeholders.append(f"[Upload {doc}]")
                
        return "\n".join(placeholders)

    def generate_info_placeholders(self, missing_info: List[str]) -> str:
        """
        Generates bracketed placeholders for missing factual information.
        """
        if not missing_info:
            return ""
            
        placeholders = []
        for info in missing_info:
            placeholders.append(f"[Provide {info}]")
            
        return "\n".join(placeholders)
