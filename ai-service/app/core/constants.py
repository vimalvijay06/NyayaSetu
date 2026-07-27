"""
NyayaSetu AI Service — Core Constants
=======================================
Shared constants used across the service.
"""

# ============================================================
# Legal Safety
# ============================================================

# Mandatory disclaimer appended to every AI-generated legal draft.
LEGAL_DRAFT_DISCLAIMER = (
    "AI-generated draft. Human/legal review required before formal use."
)

# ============================================================
# Status Strings (for when enum is not appropriate)
# ============================================================

MORE_INFORMATION_REQUIRED = "MORE_INFORMATION_REQUIRED"
HUMAN_REVIEW_REQUIRED = "HUMAN_REVIEW_REQUIRED"
LEGAL_REVIEW_REQUIRED = "LEGAL_REVIEW_REQUIRED"
INSUFFICIENT_VERIFIED_SOURCES = "INSUFFICIENT_VERIFIED_SOURCES"
NO_CURRENT_AUTOMATED_FLAG = "NO_CURRENT_AUTOMATED_FLAG"

# ============================================================
# CNR Validation
# ============================================================

# CNR format: State Code (2 chars) + District Code (2 chars) +
#             Court Number (2 chars) + Year (4 digits) +
#             Case Number (6 digits) = 16 chars total
CNR_PATTERN = r"^[A-Z]{2}[A-Z0-9]{2}[0-9]{2}[0-9]{4}[0-9]{6}$"
CNR_EXPECTED_LENGTH = 16

# ============================================================
# Supported Languages
# ============================================================

SUPPORTED_LANGUAGES = [
    "en",   # English
    "hi",   # Hindi
    "ta",   # Tamil
    "te",   # Telugu
    "kn",   # Kannada
    "ml",   # Malayalam
    "mr",   # Marathi
    "bn",   # Bengali
    "gu",   # Gujarati
    "pa",   # Punjabi
]

DEFAULT_LANGUAGE = "en"

# ============================================================
# Agent Names (used in audit logs and AgentResult)
# ============================================================

AGENT_INTAKE = "intake_agent"
AGENT_LEGAL_REASONING = "legal_reasoning_verification_agent"
AGENT_RISK_ELIGIBILITY = "risk_eligibility_agent"
AGENT_LEGAL_RESEARCH = "legal_research_agent"
AGENT_PRIORITY_ACTION = "priority_action_agent"
AGENT_AUTO_DRAFT = "auto_draft_agent"
AGENT_LEGAL_AID_MATCHING = "legal_aid_matching_agent"
AGENT_ESCALATION_TRACKING = "escalation_tracking_agent"
AGENT_EXPLAINABILITY_COMMUNICATION = "explainability_communication_agent"

# ============================================================
# Pagination
# ============================================================

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100

# ============================================================
# File Size Limits
# ============================================================

MAX_DOCUMENT_SIZE_MB = 10
MAX_DOCUMENT_SIZE_BYTES = MAX_DOCUMENT_SIZE_MB * 1024 * 1024

SUPPORTED_DOCUMENT_TYPES = [
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/tiff",
    "text/plain",
]
