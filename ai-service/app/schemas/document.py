"""
NyayaSetu AI Service — Document Schemas
========================================
Schemas for document metadata and OCR status.
"""

from typing import Optional
from datetime import datetime
from pydantic import BaseModel
from app.core.enums import InputType


class DocumentMetadata(BaseModel):
    """Uploaded document metadata."""
    document_id: str
    case_id: str
    file_name: str
    file_path: str
    mime_type: str
    file_size_bytes: int
    document_type: InputType = InputType.OTHER
    ocr_processed: bool = False
    uploaded_at: datetime = datetime.utcnow()
