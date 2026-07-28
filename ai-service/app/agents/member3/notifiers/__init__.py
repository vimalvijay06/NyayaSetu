"""
Member 3 notifier abstraction.

Common interface: send(case_id, channel, message, recipient=None) -> delivery status.
Providers are swappable (mock / Twilio / MSG91).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from app.agents.member3.schemas import DeliveryStatus, NotifyChannel


class BaseNotifier(ABC):
    channel: NotifyChannel

    @abstractmethod
    async def send(
        self,
        case_id: str,
        message: str,
        recipient: Optional[str] = None,
    ) -> DeliveryStatus:
        raise NotImplementedError
