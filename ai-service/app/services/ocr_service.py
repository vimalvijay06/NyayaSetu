"""
OCR Service
===========
Extracts text from image bytes using Tesseract OCR via pytesseract + Pillow.

Features:
  - Auto-configures Tesseract binary from TESSERACT_CMD env variable or PATH
  - Image preprocessing: grayscale, contrast enhancement, denoising for accuracy
  - Confidence scoring via Tesseract TSV output
  - Multi-language support (English default; Hindi if tessdata available)
  - Handles PNG, JPG, JPEG, TIFF, BMP, WEBP
  - Full error handling with descriptive OCRError codes
"""

import io
import os
from typing import Dict, Any, List, Optional

from PIL import Image, ImageFilter, ImageEnhance, UnidentifiedImageError

try:
    import pytesseract
    PYTESSERACT_AVAILABLE = True
except ImportError:
    PYTESSERACT_AVAILABLE = False

from app.core.config import settings


# Supported image MIME types and extensions
SUPPORTED_EXTENSIONS = {"png", "jpg", "jpeg", "tiff", "tif", "bmp", "webp"}
SUPPORTED_MIME_PREFIXES = ("image/png", "image/jpeg", "image/jpg", "image/tiff", "image/bmp", "image/webp")


class OCRError(Exception):
    """Base exception for OCR errors."""
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


class OCRService:
    """
    Production-grade OCR service backed by Tesseract v5.

    Usage:
        svc = OCRService()
        result = svc.extract_text_from_image(image_bytes)
        print(result["text"])          # Extracted text
        print(result["confidence"])    # Mean word confidence 0–100
        print(result["has_text"])      # True/False
        print(result["languages"])     # Languages used by engine
    """

    def __init__(self):
        self._configured = False
        self._tesseract_path: Optional[str] = None
        self._available_languages: List[str] = []

        if not PYTESSERACT_AVAILABLE:
            return

        # Set binary path from config (highest priority) or let pytesseract find it on PATH
        cmd = getattr(settings, "TESSERACT_CMD", "").strip()
        if cmd and os.path.isfile(cmd):
            pytesseract.pytesseract.tesseract_cmd = cmd
            self._tesseract_path = cmd
        elif os.path.isfile(r"C:\Program Files\Tesseract-OCR\tesseract.exe"):
            # Hardened Windows fallback even if TESSERACT_CMD not set correctly
            fallback = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
            pytesseract.pytesseract.tesseract_cmd = fallback
            self._tesseract_path = fallback
        else:
            # Rely on PATH — linux/mac installs
            self._tesseract_path = "tesseract"

        # Verify Tesseract is actually callable and load available languages
        try:
            langs_raw = pytesseract.get_languages(config="")
            self._available_languages = [l for l in langs_raw if l != "osd"]
            self._configured = True
        except Exception:
            self._configured = False

    def is_configured(self) -> bool:
        """Returns True if Tesseract binary is reachable and functional."""
        return PYTESSERACT_AVAILABLE and self._configured

    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """
        Preprocessing pipeline to improve OCR accuracy on document scans:
          1. Convert to RGB if necessary
          2. Convert to greyscale (L mode)
          3. Enhance contrast (factor 2.0)
          4. Sharpen for clearer text edges
          5. Scale up small images (Tesseract works best at 300 DPI equivalent)
        """
        # Ensure RGB first (handles RGBA, P-mode palette images)
        if image.mode not in ("RGB", "L"):
            image = image.convert("RGB")

        # Greyscale
        image = image.convert("L")

        # Contrast enhancement
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(2.0)

        # Sharpness
        enhancer = ImageEnhance.Sharpness(image)
        image = enhancer.enhance(2.0)

        # Scale up small images (minimum 1400px wide for document readability)
        w, h = image.size
        if w < 1400:
            scale = 1400 / w
            image = image.resize((int(w * scale), int(h * scale)), Image.LANCZOS)

        return image

    def _detect_language_config(self) -> str:
        """
        Returns the best Tesseract language config string.
        Uses eng+hin if Hindi tessdata is available, otherwise eng only.
        """
        if "hin" in self._available_languages:
            return "eng+hin"
        return "eng"

    def _compute_confidence(self, image: Image.Image, lang: str) -> float:
        """
        Computes mean word-level confidence from Tesseract TSV output.
        Returns a float 0–100, or -1.0 if confidence data unavailable.
        """
        try:
            tsv_data = pytesseract.image_to_data(
                image, lang=lang, output_type=pytesseract.Output.DICT
            )
            confidences = [
                int(c) for c in tsv_data.get("conf", [])
                if str(c).lstrip("-").isdigit() and int(c) >= 0
            ]
            if confidences:
                return round(sum(confidences) / len(confidences), 1)
        except Exception:
            pass
        return -1.0

    def extract_text_from_image(self, image_bytes: bytes) -> Dict[str, Any]:
        """
        Extract text from raw image bytes using Tesseract OCR.

        Args:
            image_bytes: Raw bytes of the image file.

        Returns:
            Dict with keys:
                text (str): Extracted text, or "" if none.
                has_text (bool): True if meaningful text was extracted.
                confidence (float): Mean word confidence 0–100, or -1 if unavailable.
                languages (list[str]): Language(s) used by Tesseract.
                message (str): Human-readable status message.

        Raises:
            OCRError: Descriptive error if OCR cannot proceed.
        """
        if not image_bytes or len(image_bytes) == 0:
            raise OCRError("EMPTY_INPUT", "Uploaded image file is empty.")

        if not PYTESSERACT_AVAILABLE:
            raise OCRError(
                "OCR_NOT_CONFIGURED",
                "pytesseract package is not installed. Run: pip install pytesseract"
            )

        if not self._configured:
            raise OCRError(
                "OCR_NOT_CONFIGURED",
                "Tesseract OCR binary is not reachable. "
                "Install Tesseract-OCR and set TESSERACT_CMD in .env, "
                "or ensure 'tesseract' is on your system PATH."
            )

        # Open image
        try:
            image = Image.open(io.BytesIO(image_bytes))
            image.load()  # Force decode to catch corrupt files early
        except UnidentifiedImageError:
            raise OCRError(
                "INVALID_IMAGE",
                "File could not be identified as a valid image. Supported: PNG, JPG, JPEG, TIFF, BMP, WEBP."
            )
        except Exception as e:
            raise OCRError("INVALID_IMAGE", f"Failed to open image: {str(e)}")

        # Preprocessing
        try:
            processed = self._preprocess_image(image)
        except Exception as e:
            # Preprocessing failed — attempt OCR on original
            processed = image

        # Language selection
        lang = self._detect_language_config()

        # OCR extraction
        try:
            extracted_text = pytesseract.image_to_string(
                processed, lang=lang, config="--psm 6"
            ).strip()
        except Exception as e:
            err_msg = str(e).lower()
            if "not installed" in err_msg or "not found" in err_msg or "tesseract" in err_msg:
                raise OCRError(
                    "OCR_NOT_CONFIGURED",
                    "Tesseract OCR executable is not installed or not found. "
                    "Install from: https://github.com/UB-Mannheim/tesseract/wiki"
                )
            raise OCRError("OCR_PROCESSING_FAILED", f"OCR extraction failed: {str(e)}")

        # Confidence scoring
        confidence = self._compute_confidence(processed, lang)

        if not extracted_text:
            return {
                "text": "",
                "has_text": False,
                "confidence": confidence,
                "languages": lang.split("+"),
                "message": "No readable text found in the image. "
                           "Ensure the image is clear, well-lit, and contains printed text."
            }

        return {
            "text": extracted_text,
            "has_text": True,
            "confidence": confidence,
            "languages": lang.split("+"),
            "message": f"Text successfully extracted via OCR ({len(extracted_text)} characters, "
                       f"confidence: {confidence if confidence >= 0 else 'N/A'}%)."
        }

    def extract_text_from_image_path(self, file_path: str) -> Dict[str, Any]:
        """
        Convenience method: extract text directly from a file path.

        Args:
            file_path: Absolute path to an image file.

        Returns:
            Same dict as extract_text_from_image().

        Raises:
            OCRError: If file not found or not readable.
        """
        if not os.path.isfile(file_path):
            raise OCRError("FILE_NOT_FOUND", f"Image file not found: {file_path}")

        try:
            with open(file_path, "rb") as f:
                return self.extract_text_from_image(f.read())
        except OCRError:
            raise
        except Exception as e:
            raise OCRError("FILE_READ_ERROR", f"Could not read image file '{file_path}': {str(e)}")
