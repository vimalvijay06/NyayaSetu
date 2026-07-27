"""
OCR Service Placeholder
=======================
Future Tesseract / Vision OCR integration for extracting text from images and scanned PDF documents.
"""


class OCRService:
    """Service wrapper for Tesseract OCR."""

    async def extract_text_from_image(self, file_bytes: bytes) -> str:
        return "OCR placeholder extracted text from document image."

    async def extract_text_from_pdf(self, file_bytes: bytes) -> str:
        return "OCR placeholder extracted text from PDF document."
