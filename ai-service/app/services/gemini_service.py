"""
Gemini Service Placeholder
==========================
Future integration with Google Gemini API for legal reasoning, document extraction, and drafting.
Do NOT call Gemini API during initialization.
"""

from typing import Optional


class GeminiService:
    """Service wrapper for Gemini API interaction."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key

    async def generate_legal_summary(self, prompt: str) -> str:
        """Placeholder for Gemini text generation."""
        return "Gemini API integration placeholder summary."
