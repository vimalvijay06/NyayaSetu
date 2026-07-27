"""
Speech Service Placeholder
==========================
Future integration for Speech-to-Text (STT) and Text-to-Speech (TTS).
"""


class SpeechService:
    """Service wrapper for STT and TTS."""

    async def transcribe_audio(self, audio_bytes: bytes, language: str = "en") -> str:
        return "Transcribed audio placeholder text."

    async def synthesize_speech(self, text: str, language: str = "en") -> bytes:
        return b"AUDIO_BYTES_PLACEHOLDER"
