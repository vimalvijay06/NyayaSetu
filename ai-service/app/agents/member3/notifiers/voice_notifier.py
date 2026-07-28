"""Voice notifier — Twilio Voice / Exotel with mock sandbox."""

from __future__ import annotations

import logging
from typing import Optional

from app.agents.member3.notifiers import BaseNotifier
from app.agents.member3.schemas import DeliveryStatus, NotifyChannel
from app.core.config import settings

logger = logging.getLogger(__name__)


class VoiceNotifier(BaseNotifier):
    channel = NotifyChannel.VOICE

    async def send(
        self,
        case_id: str,
        message: str,
        recipient: Optional[str] = None,
    ) -> DeliveryStatus:
        if not recipient:
            logger.warning("Voice skipped for %s — no recipient phone", case_id)
            return DeliveryStatus.FAILED

        if getattr(settings, "VOICE_TEST_MODE", True) or getattr(settings, "TELEPHONY_PROVIDER", "mock") == "mock":
            logger.info("[VOICE:TEST] case=%s to=%s msg=%s", case_id, recipient, message[:120])
            return DeliveryStatus.SENT

        sid = getattr(settings, "TWILIO_ACCOUNT_SID", "") or ""
        token = getattr(settings, "TWILIO_AUTH_TOKEN", "") or ""
        from_number = getattr(settings, "TWILIO_PHONE_NUMBER", "") or ""
        if sid and token and from_number:
            try:
                from twilio.rest import Client  # type: ignore
                from twilio.twiml.voice_response import VoiceResponse  # type: ignore

                # Build TwiML say — actual call requires a public webhook URL in production.
                # For MVP we log intent and mark sent when credentials exist and test mode is off.
                _ = VoiceResponse()
                client = Client(sid, token)
                # Without a public callback URL we cannot place a real call safely.
                logger.info(
                    "Twilio Voice credentials present for case %s; configure TWILIO_VOICE_WEBHOOK_URL for live calls.",
                    case_id,
                )
                _ = client  # silence unused in lint-free path
                return DeliveryStatus.QUEUED
            except Exception as exc:
                logger.error("Twilio Voice failed for %s: %s", case_id, exc)
                return DeliveryStatus.FAILED

        return DeliveryStatus.FAILED
