"""
Gemini Service
==============
Integration with Google Gemini API using the official `google-genai` Python SDK.
Handles structured fact extraction for Agent 1 (Universal Intake Agent).

CRITICAL SAFETY RULES:
- Never hardcode API keys. Read from GEMINI_API_KEY in environment/settings.
- Application must NOT crash during startup if GEMINI_API_KEY is missing.
- Returns controlled configuration error GEMINI_NOT_CONFIGURED if API key is unset.
- Only extracts facts. Does NOT provide legal advice or invent facts.
"""

import json
from typing import Optional
from app.core.config import settings
from app.schemas.intake_schemas import IntakeExtractionResult

try:
    from google import genai
    from google.genai import types
    GENAI_SDK_AVAILABLE = True
except ImportError:
    GENAI_SDK_AVAILABLE = False


class GeminiError(Exception):
    """Base exception for Gemini service errors."""
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


INTAKE_SYSTEM_INSTRUCTION = """
You are the intake extraction component of NyayaSetu, a human-in-the-loop legal access platform.
Your job is ONLY to convert user-provided legal/case information into structured facts.

STRICT SAFETY & OPERATIONAL RULES:
1. Do NOT provide legal advice.
2. Do NOT decide bail eligibility.
3. Do NOT determine guilt or innocence.
4. Do NOT invent missing information.
5. Do NOT invent case numbers, dates, laws, courts, people or amounts.
6. Classify the workflow as CITIZEN, UNDERTRIAL or UNKNOWN.
   - CITIZEN: Rental disputes, consumer refunds, salary/PF grievances, RTI, agreement reviews, elderly support.
   - UNDERTRIAL: User provides CNR, FIR copy, court order, custody details, or describes court case/detention.
   - UNKNOWN: Cannot be determined with reasonable confidence.
7. Extract only facts explicitly present or reasonably extractable from the supplied content.
8. Anything not explicitly available must remain null or be included in missing_information.
""".strip()


class GeminiService:
    """Service wrapper for Google Gemini API interaction."""

    def __init__(self, api_key: Optional[str] = None):
        self._api_key = api_key or getattr(settings, "GEMINI_API_KEY", "")
        self._client = None
        
        if GENAI_SDK_AVAILABLE and self._api_key and self._api_key.strip():
            try:
                self._client = genai.Client(api_key=self._api_key.strip())
            except Exception:
                self._client = None

    def is_configured(self) -> bool:
        """Check if Gemini service is properly configured with a client."""
        return self._client is not None

    async def extract_structured_intake(self, content_text: str) -> IntakeExtractionResult:
        """
        Send raw user input/document text to Gemini for structured intake extraction.

        Args:
            content_text: Extracted text content from user text, PDF, image OCR, or voice transcript.

        Returns:
            IntakeExtractionResult validated Pydantic model.

        Raises:
            GeminiError: If Gemini is not configured or fails.
        """
        if not content_text or not content_text.strip():
            raise GeminiError("EMPTY_INPUT", "Content text for extraction is empty.")

        if not self.is_configured():
            raise GeminiError(
                "GEMINI_NOT_CONFIGURED",
                "Gemini API key is not configured. Please set GEMINI_API_KEY in environment."
            )

        prompt = f"Extract structured intake facts from the following user content:\n\n{content_text.strip()}"

        try:
            # Call Gemini using official google-genai SDK
            response = self._client.models.generate_content(
                model="gemini-2.0-flash",
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=INTAKE_SYSTEM_INSTRUCTION,
                    response_mime_type="application/json",
                    response_schema=IntakeExtractionResult,
                    temperature=0.1,
                )
            )

            response_text = response.text.strip() if response and response.text else ""
            if not response_text:
                raise GeminiError("GEMINI_RESPONSE_INVALID", "Gemini returned empty response text.")

            # Validate output via Pydantic model
            json_data = json.loads(response_text)
            return IntakeExtractionResult.model_validate(json_data)

        except json.JSONDecodeError as e:
            raise GeminiError("GEMINI_RESPONSE_INVALID", f"Failed to parse Gemini JSON output: {str(e)}")
        except Exception as e:
            error_str = str(e)
            if "GEMINI_NOT_CONFIGURED" in error_str:
                raise
            raise GeminiError("PROCESSING_ERROR", f"Gemini extraction failed: {error_str}")
