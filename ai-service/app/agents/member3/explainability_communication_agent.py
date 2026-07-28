"""
MEMBER 3 — AGENT 9: EXPLAINABILITY & COMMUNICATION AGENT
=========================================================
Generate plain-language explanations (en/ta/hi) and deliver via
dashboard / SMS / voice notifiers.

Uses Gemini when GEMINI_API_KEY is set; otherwise deterministic templates.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional, Tuple, Union

from app.agents.member3.db.repository import Member3Repository, repository
from app.agents.member3.notifiers.dashboard_notifier import DashboardNotifier
from app.agents.member3.notifiers.sms_notifier import SmsNotifier
from app.agents.member3.notifiers.voice_notifier import VoiceNotifier
from app.agents.member3.prompts import build_explanation_prompt
from app.agents.member3.schemas import (
    DeliveryStatus,
    ExplanationOf,
    LanguagePreference,
    NotificationResult,
    NotifyChannel,
    NotifyRequest,
)
from app.agents.member3.utils import plain_language_fallback
from app.core.constants import AGENT_EXPLAINABILITY_COMMUNICATION
from app.core.enums import AgentStatus, CommunicationChannel
from app.core.config import settings
from app.schemas.agent_result import AgentResult
from app.schemas.case_state import CaseState, Notification


class ExplainabilityCommunicationAgent:
    """Agent 9: Explainability & Communication."""

    def __init__(
        self,
        repo: Optional[Member3Repository] = None,
        sms: Optional[SmsNotifier] = None,
        voice: Optional[VoiceNotifier] = None,
        dashboard: Optional[DashboardNotifier] = None,
    ):
        self.agent_name = AGENT_EXPLAINABILITY_COMMUNICATION
        self.repo = repo or repository
        self.sms = sms or SmsNotifier()
        self.voice = voice or VoiceNotifier()
        self.dashboard = dashboard or DashboardNotifier()

    async def generate_message(self, request: NotifyRequest) -> str:
        if request.message:
            return request.message

        context = dict(request.context or {})
        context.setdefault("case_id", request.case_id)
        lang = request.language.value if isinstance(request.language, LanguagePreference) else str(request.language)

        # Try Gemini
        api_key = getattr(settings, "GEMINI_API_KEY", "") or ""
        if api_key:
            try:
                text = await self._gemini_generate(lang, request.explanation_of.value, context)
                if text:
                    return text.strip()
            except Exception:
                pass

        return plain_language_fallback(lang, request.explanation_of.value, context)

    async def _gemini_generate(self, language: str, explanation_of: str, context: Dict[str, Any]) -> str:
        prompt = build_explanation_prompt(language, explanation_of, context)
        # Prefer google-genai (in requirements); fall back to google.generativeai
        try:
            from google import genai  # type: ignore

            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            response = client.models.generate_content(
                model=getattr(settings, "GEMINI_MODEL", "gemini-2.0-flash"),
                contents=prompt,
            )
            return getattr(response, "text", None) or str(response)
        except Exception:
            pass

        try:
            import google.generativeai as genai_legacy  # type: ignore

            genai_legacy.configure(api_key=settings.GEMINI_API_KEY)
            model = genai_legacy.GenerativeModel(getattr(settings, "GEMINI_MODEL", "gemini-pro"))
            response = model.generate_content(prompt)
            return response.text or ""
        except Exception as exc:
            raise RuntimeError(f"Gemini generation failed: {exc}") from exc

    async def notify(self, request: NotifyRequest) -> NotificationResult:
        message = await self.generate_message(request)
        recipient = request.recipient

        if request.channel == NotifyChannel.SMS:
            status = await self.sms.send(request.case_id, message, recipient)
        elif request.channel == NotifyChannel.VOICE:
            status = await self.voice.send(request.case_id, message, recipient)
        else:
            status = await self.dashboard.send(request.case_id, message, recipient)

        result = NotificationResult(
            case_id=request.case_id,
            channel=request.channel,
            language=request.language,
            message=message,
            explanation_of=request.explanation_of,
            sent_at=datetime.utcnow(),
            delivery_status=status,
        )
        self.repo.log_notification(result.model_dump())
        return result

    async def process(self, case_state: Union[CaseState, Dict[str, Any]]) -> Tuple[AgentResult, CaseState]:
        if isinstance(case_state, dict):
            state = CaseState.model_validate(case_state)
        else:
            state = case_state

        updated_state = state.model_copy(deep=True)
        explanations = list(updated_state.explanations or [])
        notifications = list(updated_state.notifications or [])

        lang_raw = (updated_state.language or "en")[:2].lower()
        try:
            language = LanguagePreference(lang_raw)
        except ValueError:
            language = LanguagePreference.EN

        context: Dict[str, Any] = {
            "case_id": updated_state.case_id,
            "priority": updated_state.priority,
            "priority_reason": "; ".join(updated_state.priority_reasons or []) or None,
            "authority_name": (
                updated_state.legal_aid_route.organisation_name
                if updated_state.legal_aid_route
                else None
            ),
            "authority_type": (
                str(updated_state.legal_aid_route.route_type)
                if updated_state.legal_aid_route
                else None
            ),
            "tracking_status": updated_state.tracking_status,
            "state": updated_state.tracking_status,
            "case_type": updated_state.case_category,
            "district": updated_state.district,
        }

        # Priority explanation
        priority_msg = await self.generate_message(
            NotifyRequest(
                case_id=updated_state.case_id,
                channel=NotifyChannel.DASHBOARD,
                language=language,
                explanation_of=ExplanationOf.PRIORITY,
                context=context,
            )
        )
        explanations.append(priority_msg)

        if updated_state.legal_aid_route:
            auth_msg = await self.generate_message(
                NotifyRequest(
                    case_id=updated_state.case_id,
                    channel=NotifyChannel.DASHBOARD,
                    language=language,
                    explanation_of=ExplanationOf.AUTHORITY_SELECTION,
                    context=context,
                )
            )
            explanations.append(auth_msg)

        if updated_state.missing_information:
            explanations.append(
                f"Missing facts requiring attention: {', '.join(updated_state.missing_information)}"
            )

        # Dashboard notification
        phone = None
        if updated_state.extracted_facts and isinstance(updated_state.extracted_facts, dict):
            phone = updated_state.extracted_facts.get("phone") or updated_state.extracted_facts.get("contact_phone")

        dash = await self.notify(
            NotifyRequest(
                case_id=updated_state.case_id,
                channel=NotifyChannel.DASHBOARD,
                language=language,
                explanation_of=ExplanationOf.STATUS,
                recipient=updated_state.user_id or "primary_user",
                context=context,
            )
        )
        notifications.append(
            Notification(
                channel=CommunicationChannel.WEB,
                recipient=updated_state.user_id or "primary_user",
                message=dash.message,
                is_sent=dash.delivery_status in {DeliveryStatus.SENT, DeliveryStatus.DELIVERED},
                sent_at=dash.sent_at,
            )
        )

        # Optional SMS for undertrial family / citizen with phone
        if str(updated_state.workflow_type).upper() == "UNDERTRIAL" or phone:
            sms = await self.notify(
                NotifyRequest(
                    case_id=updated_state.case_id,
                    channel=NotifyChannel.SMS,
                    language=language,
                    explanation_of=ExplanationOf.STATUS,
                    recipient=phone or "authorised_family_contact",
                    context=context,
                )
            )
            notifications.append(
                Notification(
                    channel=CommunicationChannel.SMS,
                    recipient=phone or "authorised_family_contact",
                    message=sms.message,
                    is_sent=sms.delivery_status in {DeliveryStatus.SENT, DeliveryStatus.DELIVERED},
                    sent_at=sms.sent_at,
                )
            )

        updated_state.explanations = explanations
        updated_state.notifications = notifications

        result = AgentResult(
            agent_name=self.agent_name,
            case_id=updated_state.case_id,
            status=AgentStatus.SUCCESS,
            data={
                "explanations_count": len(explanations),
                "queued_notifications_count": len(notifications),
                "last_notification": dash.model_dump(),
            },
            explanation="Synthesised multilingual explainability summary and queued notifications.",
            human_review_required=updated_state.human_review_required,
        )
        return result, updated_state
