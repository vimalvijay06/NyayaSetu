"""
Gemini Service
==============
Integration with Google Gemini API using the official `google-genai` Python SDK.
All calls pass through this centralized service layer.
Runs fully offline when GEMINI_ENABLED=false or API key is unconfigured.
"""

import os
import re
import json
import asyncio
from typing import Optional, Dict, Any, List

from app.core.config import settings
from app.schemas.intake_schemas import IntakeExtractionResult
from app.schemas.verification_schemas import CitizenReasoningResult
from app.prompts.intake_prompts import INTAKE_SYSTEM_INSTRUCTION, INTAKE_PROMPT_VERSION
from app.prompts.legal_reasoning_prompts import (
    REASONING_SYSTEM_INSTRUCTION,
    UNDERTRIAL_EXPLANATION_INSTRUCTION,
    CITIZEN_REASONING_VERSION,
    UNDERTRIAL_EXPLANATION_VERSION,
)
from app.prompts.screening_explanation_prompts import (
    SCREENING_EXPLANATION_INSTRUCTION,
    SCREENING_EXPLANATION_VERSION,
)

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


def sanitize_pii(text: str) -> str:
    """Sanitize sensitive identifiers (emails and phone numbers) from prompt text."""
    if not text:
        return ""
    # Redact email patterns
    text = re.sub(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", "[EMAIL_REDACTED]", text)
    # Redact phone number patterns (10 digit, +91, dashes)
    text = re.sub(r"\b\d{10}\b|\b\d{3}[-\s]\d{3}[-\s]\d{4}\b|\+91\s?\d{10}", "[PHONE_REDACTED]", text)
    return text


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
        """Check if Gemini service is configured with a client."""
        return self._client is not None

    async def _call_gemini_with_retry(
        self,
        system_instruction: str,
        prompt: str,
        response_schema: Optional[Any] = None,
        temperature: float = 0.1
    ) -> str:
        """
        Executes a Gemini SDK call in a background thread with timeout and exponential retry backoff.
        """
        # Validate overall toggle status
        if not getattr(settings, "GEMINI_ENABLED", True):
            raise GeminiError("GEMINI_DISABLED", "Gemini API integration is disabled in configurations.")

        if not self.is_configured():
            raise GeminiError(
                "GEMINI_NOT_CONFIGURED",
                "Gemini API key is not configured. Please set GEMINI_API_KEY in environment."
            )

        max_retries = getattr(settings, "GEMINI_MAX_RETRIES", 5)
        base_delay = getattr(settings, "GEMINI_RETRY_BASE_DELAY", 2.0)
        timeout = getattr(settings, "GEMINI_TIMEOUT_SECONDS", 30)

        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json" if response_schema else "text/plain",
            response_schema=response_schema if response_schema else None,
            temperature=temperature,
        )

        last_error = None
        for attempt in range(1, max_retries + 1):
            try:
                def _blocking_call():
                    return self._client.models.generate_content(
                        model=getattr(settings, "GEMINI_MODEL", "gemini-2.0-flash"),
                        contents=prompt,
                        config=config
                    )

                response = await asyncio.wait_for(
                    asyncio.to_thread(_blocking_call),
                    timeout=float(timeout)
                )

                response_text = response.text.strip() if response and response.text else ""
                if not response_text:
                    raise GeminiError("GEMINI_RESPONSE_INVALID", "Gemini returned empty response text.")
                return response_text

            except asyncio.TimeoutError:
                last_error = GeminiError("GEMINI_TIMEOUT", f"Gemini API request timed out after {timeout} seconds.")
            except Exception as e:
                err_str = str(e)
                if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str or "quota" in err_str.lower():
                    last_error = GeminiError("GEMINI_RATE_LIMITED", f"Gemini API quota exceeded: {err_str}")
                elif "500" in err_str or "503" in err_str or "unavailable" in err_str.lower():
                    last_error = GeminiError("GEMINI_PROVIDER_ERROR", f"Gemini transient provider error: {err_str}")
                elif "network" in err_str.lower() or "connection" in err_str.lower() or "http" in err_str.lower():
                    last_error = GeminiError("GEMINI_NETWORK_ERROR", f"Gemini network connection issue: {err_str}")
                else:
                    raise GeminiError("PROCESSING_ERROR", f"Gemini API execution error: {err_str}")

            # Sleep with exponential backoff delay before retrying
            delay = base_delay * (2 ** (attempt - 1))
            await asyncio.sleep(delay)

        raise last_error

    async def extract_structured_intake(self, content_text: str) -> IntakeExtractionResult:
        """
        Send raw user input/document text to Gemini for structured intake extraction.
        """
        if not getattr(settings, "AGENT1_GEMINI_ENABLED", True):
            raise GeminiError("GEMINI_DISABLED", "Agent 1 Gemini integration is disabled.")

        if not content_text or not content_text.strip():
            raise GeminiError("EMPTY_INPUT", "Content text for extraction is empty.")

        sanitized_text = sanitize_pii(content_text.strip())
        prompt = f"Extract structured intake facts from the following user content:\n\n{sanitized_text}"

        try:
            response_text = await self._call_gemini_with_retry(
                system_instruction=INTAKE_SYSTEM_INSTRUCTION,
                prompt=prompt,
                response_schema=IntakeExtractionResult,
                temperature=0.1
            )
            json_data = json.loads(response_text)
            return IntakeExtractionResult.model_validate(json_data)

        except json.JSONDecodeError as e:
            raise GeminiError("GEMINI_RESPONSE_INVALID", f"Failed to parse Gemini JSON output: {str(e)}")
        except Exception as e:
            if isinstance(e, GeminiError):
                raise
            raise GeminiError("PROCESSING_ERROR", f"Gemini extraction failed: {str(e)}")

    async def generate_legal_reasoning(
        self,
        problem_description: str,
        extracted_facts: dict,
        verified_law: dict
    ) -> CitizenReasoningResult:
        """
        Send citizen case facts and verified legal route options to Gemini for structured reasoning.
        """
        if not getattr(settings, "AGENT2_GEMINI_ENABLED", True):
            raise GeminiError("GEMINI_DISABLED", "Agent 2 Gemini integration is disabled.")

        sanitized_desc = sanitize_pii(problem_description)
        prompt = f"""
Case Description: {sanitized_desc}
Extracted Facts: {json.dumps(extracted_facts)}
Verified Legal Knowledge: {json.dumps(verified_law)}

Analyze the case using ONLY the provided verified legal knowledge. If the provided legal knowledge is insufficient to answer or classify the case, make sure to set the explanation to contain 'INSUFFICIENT_VERIFIED_LEGAL_INFORMATION' or check the human_review_required flag as true.
""".strip()

        try:
            response_text = await self._call_gemini_with_retry(
                system_instruction=REASONING_SYSTEM_INSTRUCTION,
                prompt=prompt,
                response_schema=CitizenReasoningResult,
                temperature=0.1
            )
            json_data = json.loads(response_text)
            return CitizenReasoningResult.model_validate(json_data)

        except json.JSONDecodeError as e:
            raise GeminiError("GEMINI_RESPONSE_INVALID", f"Failed to parse Gemini JSON output: {str(e)}")
        except Exception as e:
            if isinstance(e, GeminiError):
                raise
            raise GeminiError("PROCESSING_ERROR", f"Gemini reasoning failed: {str(e)}")

    async def generate_undertrial_explanation(
        self,
        user_data: dict,
        user_acts: List[str],
        provider_data: dict,
        mismatches: List[str]
    ) -> str:
        """
        Explain calculated verification matches and mismatches.
        """
        if not getattr(settings, "AGENT2_GEMINI_ENABLED", True):
            raise GeminiError("GEMINI_DISABLED", "Agent 2 Gemini integration is disabled.")

        prompt = f"""
Analyze the case verification summary below.
User provided facts:
- FIR: {user_data.get('fir_number')}
- Court: {user_data.get('court')}
- District: {user_data.get('district')}
- Acts/Sections: {user_acts}

Provider retrieved facts:
- FIR: {provider_data.get('fir_number')}
- Court: {provider_data.get('court')}
- District: {provider_data.get('district')}
- Acts/Sections: {provider_data.get('acts_sections')}

Discrepancy items detected:
{json.dumps(mismatches)}

Provide a concise, neutral, citizen-friendly summary of the matching results and mismatches.
""".strip()

        try:
            response_text = await self._call_gemini_with_retry(
                system_instruction=UNDERTRIAL_EXPLANATION_INSTRUCTION,
                prompt=prompt,
                temperature=0.1
            )
            return response_text
        except Exception as e:
            if isinstance(e, GeminiError):
                raise
            raise GeminiError("PROCESSING_ERROR", f"Gemini explanation generation failed: {str(e)}")

    async def generate_screening_explanation(
        self,
        status: str,
        triggered_rules: List[str],
        calculations: Dict[str, Any],
        missing_info: List[str],
        source_metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Optional plaintext explanation of deterministic rule engine results.
        """
        if not getattr(settings, "AGENT3_GEMINI_EXPLANATION_ENABLED", True):
            raise GeminiError("GEMINI_DISABLED", "Agent 3 Gemini explanation integration is disabled.")

        prompt = f"""
Calculated Screening Status: {status}
Triggered Rule IDs: {triggered_rules}
Calculation Details: {json.dumps(calculations)}
Missing Variables: {missing_info}
Source Provenance Metadata: {json.dumps(source_metadata) if source_metadata else 'None'}

Provide a concise plain-language summary explaining these screening facts to the user.
""".strip()

        try:
            response_text = await self._call_gemini_with_retry(
                system_instruction=SCREENING_EXPLANATION_INSTRUCTION,
                prompt=prompt,
                temperature=0.1
            )
            return response_text
        except Exception as e:
            if isinstance(e, GeminiError):
                raise
            raise GeminiError("PROCESSING_ERROR", f"Gemini screening explanation failed: {str(e)}")
