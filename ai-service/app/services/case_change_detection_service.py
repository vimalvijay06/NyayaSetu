"""
NyayaSetu AI Service — Case Change Detection Service
=====================================================
Detects changes between previous and current CaseDataRecord snapshots deterministically.
Does not use LLMs for comparison. Exposes structured change events.
"""

from typing import Any, Dict, List, Optional
from app.schemas.case_data_schemas import CaseDataRecord


class CaseChangeDetectionService:
    """Deterministic snapshot change detector."""

    @staticmethod
    def detect_changes(previous: Dict[str, Any], current: Dict[str, Any]) -> List[str]:
        """
        Compare previous snapshot dict against current snapshot dict and return event flags.
        """
        events: List[str] = []

        if not previous or not current:
            return events

        # 1. Status change
        if previous.get("case_status") != current.get("case_status"):
            events.append("CASE_STATUS_CHANGED")
            if current.get("case_status") in ("DISPOSED", "CLOSED", "DECIDED"):
                events.append("CASE_DISPOSED")

        # 2. Next hearing date change
        if previous.get("next_hearing_date") != current.get("next_hearing_date"):
            events.append("NEXT_HEARING_CHANGED")
            if current.get("next_hearing_date"):
                events.append("NEW_HEARING_ENTRY")

        # 3. Court change
        if previous.get("court") != current.get("court"):
            events.append("COURT_CHANGED")

        # 4. Orders count change
        prev_orders = previous.get("orders") or []
        curr_orders = current.get("orders") or []
        if len(curr_orders) > len(prev_orders):
            events.append("NEW_ORDER_AVAILABLE")

        return events
