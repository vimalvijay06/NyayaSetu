"""NyayaSetu AI Service — Schemas package."""
from app.schemas.case_state import CaseState, DocumentInfo, LegalSource, Precedent, RiskFlag, DraftDocument, LegalAidRoute, TimelineEvent, Notification
from app.schemas.agent_result import AgentResult, AgentRequest, AgentResponse

__all__ = [
    "CaseState",
    "DocumentInfo",
    "LegalSource",
    "Precedent",
    "RiskFlag",
    "DraftDocument",
    "LegalAidRoute",
    "TimelineEvent",
    "Notification",
    "AgentResult",
    "AgentRequest",
    "AgentResponse",
]
