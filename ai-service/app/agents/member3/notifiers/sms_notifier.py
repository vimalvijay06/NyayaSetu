"""SMS notifier — Twilio primary, MSG91 fallback, mock when unconfigured."""

from __future__ import annotations

import logging
from typing import Optional

from app.agents.member3.notifiers import BaseNotifier
from app.agents.member3.schemas import DeliveryStatus, NotifyChannel
from app.core.config import settings

logger = logging.getLogger(__name__)


class SmsNotifier(BaseNotifier):
    channel = NotifyChannel.SMS

    async def send(
        self,
        case_id: str,
        message: str,
        recipient: Optional[str] = None,
    ) -> DeliveryStatus:
        if not recipient:
            logger.warning("SMS skipped for %s — no recipient phone", case_id)
            return DeliveryStatus.FAILED

        # Test / sandbox mode
        if getattr(settings, "SMS_TEST_MODE", True) or getattr(settings, "TELEPHONY_PROVIDER", "mock") == "mock":
            logger.info("[SMS:TEST] case=%s to=%s msg=%s", case_id, recipient, message[:120])
            return DeliveryStatus.SENT

        # Twilio primary
        sid = getattr(settings, "TWILIO_ACCOUNT_SID", "") or ""
        token = getattr(settings, "TWILIO_AUTH_TOKEN", "") or ""
        from_number = getattr(settings, "TWILIO_PHONE_NUMBER", "") or ""
        if sid and token and from_number:
            try:
                from twilio.rest import Client  # type: ignore

                client = Client(sid, token)
                client.messages.create(body=message, from_=from_number, to=recipient)
                return DeliveryStatus.SENT
            except Exception as exc:
                logger.error("Twilio SMS failed for %s: %s — trying MSG91", case_id, exc)

        # MSG91 fallback
        msg91_key = getattr(settings, "MSG91_API_KEY", "") or ""
        if msg91_key:
            try:
                import httpx

                async with httpx.AsyncClient(timeout=15) as http:
                    resp = await http.post(
                        "https://control.msg91.com/api/v5/flow/",
                        headers={"authkey": msg91_key, "Content-Type": "application/json"},
                        json={
                            "template_id": getattr(settings, "MSG91_TEMPLATE_ID", ""),
                            "recipients": [{"mobiles": recipient.lstrip("+"), "message": message}],
                        },
                    )
                    if resp.status_code < 300:
                        return DeliveryStatus.SENT
            except Exception as exc:
                logger.error("MSG91 SMS failed for %s: %s", case_id, exc)

        logger.warning("No SMS provider configured; queuing as failed for %s", case_id)
        return DeliveryStatus.FAILED
