"""
Speech Service
==============
Clean interface for Speech-to-Text (STT) and Text-to-Speech (TTS).
Returns SPEECH_SERVICE_NOT_CONFIGURED when no STT provider is configured.
"""

from typing import Dict, Any
from app.core.config import settings


class SpeechError(Exception):
    """Base exception for Speech service errors."""
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


class SpeechService:
    """Service interface for audio transcription and speech synthesis."""

    def __init__(self):
        self.provider = getattr(settings, "SPEECH_PROVIDER", "none")

    def transcribe_audio(self, audio_bytes: bytes, language: str = "en") -> Dict[str, Any]:
        """
        Transcribe audio bytes to text.

        Args:
            audio_bytes: Raw audio file bytes.
            language: Expected language code (e.g. 'en', 'hi').

        Returns:
            Dict with transcribed text.

        Raises:
            SpeechError: If speech service is not configured or audio is invalid.
        """
        if not audio_bytes or len(audio_bytes) == 0:
            raise SpeechError("EMPTY_INPUT", "Uploaded audio file is empty.")

        if not self.provider or self.provider.lower() in ("none", "mock", "not_configured"):
            raise SpeechError(
                "SPEECH_SERVICE_NOT_CONFIGURED",
                "Speech-to-Text provider is not configured. Audio processing is unavailable."
            )

        # Future integration plug point for real STT provider (e.g. Whisper / Exotel / Google STT)
        raise SpeechError(
            "SPEECH_SERVICE_NOT_CONFIGURED",
            f"Speech provider '{self.provider}' is not supported in current environment."
        )

    def synthesize_speech(self, text: str, language: str = "en") -> bytes:
        """Synthesize text to speech audio bytes (future plug point)."""
        raise SpeechError(
            "SPEECH_SERVICE_NOT_CONFIGURED",
            "Text-to-Speech provider is not configured."
        )
