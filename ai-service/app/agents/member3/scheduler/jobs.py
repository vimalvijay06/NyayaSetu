"""
Member 3 scheduler — APScheduler jobs for reminders and escalations.

Jobs call into Agent 8 (timeline updates) and Agent 9 (notifications).
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional

from app.agents.member3.escalation_tracking_agent import EscalationTrackingAgent
from app.agents.member3.explainability_communication_agent import ExplainabilityCommunicationAgent
from app.agents.member3.schemas import (
    ExplanationOf,
    LanguagePreference,
    NotifyChannel,
    NotifyRequest,
    SlaStatus,
    TimelineState,
    UpdateStateRequest,
)
from app.core.config import settings

logger = logging.getLogger(__name__)

_scheduler = None


async def scan_sla_and_notify(
    tracking_agent: Optional[EscalationTrackingAgent] = None,
    communication_agent: Optional[ExplainabilityCommunicationAgent] = None,
) -> dict:
    """
    Scan all tracked cases; send reminders for at_risk, escalate for breached.
    Returns a summary dict (useful for tests and /docs probing).
    """
    tracking_agent = tracking_agent or EscalationTrackingAgent()
    communication_agent = communication_agent or ExplainabilityCommunicationAgent()
    repo = tracking_agent.repo

    reminded = 0
    escalated = 0
    now = datetime.utcnow()

    for meta in repo.list_cases_for_sla_scan():
        case_id = meta["case_id"]
        deadline = meta.get("next_deadline")
        if not deadline:
            continue

        snap = repo.get_tracking(case_id)
        if snap.sla_status == SlaStatus.BREACHED:
            await tracking_agent.update_state(
                UpdateStateRequest(
                    case_id=case_id,
                    state=TimelineState.ESCALATED.value,
                    actor="scheduler",
                    notes=f"SLA breached (deadline {deadline.isoformat()})",
                ),
                case_type=meta.get("case_type"),
            )
            await communication_agent.notify(
                NotifyRequest(
                    case_id=case_id,
                    channel=NotifyChannel.DASHBOARD,
                    language=LanguagePreference.EN,
                    explanation_of=ExplanationOf.ESCALATION,
                    context={
                        "case_id": case_id,
                        "state": TimelineState.ESCALATED.value,
                        "sla_status": SlaStatus.BREACHED.value,
                        "reason": "Deadline missed",
                    },
                )
            )
            escalated += 1
        elif snap.sla_status == SlaStatus.AT_RISK:
            # Avoid duplicate reminder spam: only if last state is not already Reminder Sent
            if snap.current_state != TimelineState.REMINDER_SENT.value:
                await tracking_agent.update_state(
                    UpdateStateRequest(
                        case_id=case_id,
                        state=TimelineState.REMINDER_SENT.value,
                        actor="scheduler",
                        notes=f"Reminder before deadline {deadline.isoformat()} (now={now.isoformat()})",
                        next_deadline=deadline,
                    ),
                    case_type=meta.get("case_type"),
                )
                await communication_agent.notify(
                    NotifyRequest(
                        case_id=case_id,
                        channel=NotifyChannel.DASHBOARD,
                        language=LanguagePreference.EN,
                        explanation_of=ExplanationOf.REMINDER,
                        context={
                            "case_id": case_id,
                            "state": TimelineState.REMINDER_SENT.value,
                            "sla_status": SlaStatus.AT_RISK.value,
                        },
                    )
                )
                reminded += 1

    summary = {"reminded": reminded, "escalated": escalated, "scanned_at": now.isoformat()}
    logger.info("SLA scan complete: %s", summary)
    return summary


def start_scheduler() -> None:
    """Start APScheduler background jobs if enabled."""
    global _scheduler
    if not getattr(settings, "MEMBER3_SCHEDULER_ENABLED", True):
        logger.info("Member 3 scheduler disabled via config")
        return
    if _scheduler is not None:
        return
    try:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler  # type: ignore
    except ImportError:
        logger.warning("APScheduler not installed — Member 3 SLA jobs will not run automatically")
        return

    _scheduler = AsyncIOScheduler()
    hours = getattr(settings, "MEMBER3_SLA_SCAN_HOURS", 1)
    _scheduler.add_job(scan_sla_and_notify, "interval", hours=hours, id="member3_sla_scan")
    _scheduler.start()
    logger.info("Member 3 SLA scheduler started (every %s hour(s))", hours)


def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
