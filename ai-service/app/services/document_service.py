"""
Document Processing Service
===========================
Handles text extraction from uploaded PDF documents.
"""

import io
from typing import Dict, Any
from pypdf import PdfReader


class DocumentExtractionError(Exception):
    """Base exception for document processing errors."""
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


class DocumentService:
    """Service for extracting text and metadata from PDF files."""

    def extract_text_from_pdf(self, pdf_bytes: bytes) -> Dict[str, Any]:
        """
        Extract text from PDF file bytes.

        Args:
            pdf_bytes: Raw bytes of the PDF file.

        Returns:
            Dict containing:
                - text: Extracted text content
                - num_pages: Total pages
                - is_scanned: True if no text was extracted (may need OCR)
                - is_encrypted: True if PDF was encrypted

        Raises:
            DocumentExtractionError: If PDF is invalid, empty, or corrupt.
        """
        if not pdf_bytes or len(pdf_bytes) == 0:
            raise DocumentExtractionError("EMPTY_INPUT", "Uploaded PDF file is empty.")

        try:
            stream = io.BytesIO(pdf_bytes)
            reader = PdfReader(stream)
        except Exception as e:
            raise DocumentExtractionError("INVALID_PDF", f"Failed to parse PDF document: {str(e)}")

        if reader.is_encrypted:
            try:
                # Try decrypting with empty password
                decrypt_success = reader.decrypt("")
                if not decrypt_success:
                    raise DocumentExtractionError("PDF_ENCRYPTED", "PDF document is encrypted and password-protected.")
            except Exception:
                raise DocumentExtractionError("PDF_ENCRYPTED", "PDF document is encrypted and password-protected.")

        num_pages = len(reader.pages)
        if num_pages == 0:
            raise DocumentExtractionError("INVALID_PDF", "PDF document contains no pages.")

        extracted_text_pages = []
        for i, page in enumerate(reader.pages):
            try:
                page_text = page.extract_text() or ""
                if page_text.strip():
                    extracted_text_pages.append(page_text.strip())
            except Exception:
                continue

        full_text = "\n\n".join(extracted_text_pages).strip()

        if not full_text:
            return {
                "text": "",
                "num_pages": num_pages,
                "is_scanned": True,
                "needs_ocr": True,
                "message": "PDF appears to be scanned or contains no extractable text. OCR required."
            }

        return {
            "text": full_text,
            "num_pages": num_pages,
            "is_scanned": False,
            "needs_ocr": False,
            "message": "Text successfully extracted from PDF."
        }
