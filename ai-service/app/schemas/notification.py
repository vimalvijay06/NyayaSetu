"""
NyayaSetu AI Service — Notification Schema
===========================================
Schemas for notification events and delivery.
"""

from typing import Optional
from datetime import datetime
from pydantic import BaseModel
from app.core.enums import CommunicationChannel


class NotificationCreate(BaseModel):
    """Payload to trigger a notification."""
    case_id: str
    recipient: str
    channel: CommunicationChannel
    message: str


class NotificationItem(BaseModel):
    """Notification record representation."""
    notification_id: str
    case_id: str
    recipient: str
    channel: CommunicationChannel
    message: str
    is_sent: bool = False
    sent_at: Optional[datetime] = None
    created_at: datetime = datetime.utcnow()
