"""NyayaSetu AI Service — Communication Provider Package."""
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


class BaseCommunicationProvider(ABC):
    """Abstract interface for sending notifications (SMS, Phone/Voice, Email)."""

    @abstractmethod
    async def send_sms(self, recipient_phone: str, message: str) -> bool:
        """Send an SMS notification."""
        pass

    @abstractmethod
    async def initiate_voice_call(self, recipient_phone: str, audio_payload: Dict[str, Any]) -> bool:
        """Initiate an automated voice notification call."""
        pass
