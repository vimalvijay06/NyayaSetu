"""Dashboard notifier — queues status updates for React frontend via API/DB."""

from __future__ import annotations

import logging
from typing import Optional

from app.agents.member3.notifiers import BaseNotifier
from app.agents.member3.schemas import DeliveryStatus, NotifyChannel

logger = logging.getLogger(__name__)


class DashboardNotifier(BaseNotifier):
    channel = NotifyChannel.DASHBOARD

    def __init__(self) -> None:
        self._inbox: list[dict] = []

    async def send(
        self,
        case_id: str,
        message: str,
        recipient: Optional[str] = None,
    ) -> DeliveryStatus:
        item = {
            "case_id": case_id,
            "recipient": recipient or "primary_user",
            "message": message,
            "channel": self.channel.value,
        }
        self._inbox.append(item)
        logger.info("[DASHBOARD] case=%s recipient=%s", case_id, item["recipient"])
        return DeliveryStatus.DELIVERED

    def list_for_case(self, case_id: str) -> list[dict]:
        return [i for i in self._inbox if i["case_id"] == case_id]
