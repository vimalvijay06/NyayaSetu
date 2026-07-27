"""
OCR Service
===========
Extracts text from images using Pillow and pytesseract.
"""

import io
from typing import Dict, Any
from PIL import Image, UnidentifiedImageError

try:
    import pytesseract
    PYTESSERACT_AVAILABLE = True
except ImportError:
    PYTESSERACT_AVAILABLE = False

from app.core.config import settings


class OCRError(Exception):
    """Base exception for OCR errors."""
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


class OCRService:
    """Service wrapper for Tesseract OCR."""

    def __init__(self):
        # Configure tesseract_cmd if set in environment
        if PYTESSERACT_AVAILABLE and getattr(settings, "TESSERACT_CMD", None):
            pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD

    def extract_text_from_image(self, image_bytes: bytes) -> Dict[str, Any]:
        """
        Extract text from image file bytes (PNG, JPG, JPEG).

        Args:
            image_bytes: Raw bytes of the image.

        Returns:
            Dict containing extracted text and metadata.

        Raises:
            OCRError: If image is invalid or Tesseract is not configured.
        """
        if not image_bytes or len(image_bytes) == 0:
            raise OCRError("EMPTY_INPUT", "Uploaded image file is empty.")

        if not PYTESSERACT_AVAILABLE:
            raise OCRError("OCR_NOT_CONFIGURED", "pytesseract package is not installed.")

        try:
            image = Image.open(io.BytesIO(image_bytes))
        except UnidentifiedImageError:
            raise OCRError("INVALID_IMAGE", "File could not be identified as a valid image (PNG/JPG/JPEG).")
        except Exception as e:
            raise OCRError("INVALID_IMAGE", f"Failed to open image: {str(e)}")

        try:
            extracted_text = pytesseract.image_to_string(image).strip()
        except Exception as e:
            # Catch TesseractNotFoundError or engine failures
            error_msg = str(e).lower()
            if "not installed" in error_msg or "not found" in error_msg or "tesseract" in error_msg:
                raise OCRError(
                    "OCR_NOT_CONFIGURED",
                    "Tesseract OCR executable is not installed or not configured in system PATH."
                )
            raise OCRError("OCR_PROCESSING_FAILED", f"OCR extraction failed: {str(e)}")

        if not extracted_text:
            return {
                "text": "",
                "has_text": False,
                "message": "No readable text found in the image."
            }

        return {
            "text": extracted_text,
            "has_text": True,
            "message": "Text successfully extracted via OCR."
        }
