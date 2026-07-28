"""
Member 3 — Gemini prompt templates for Agent 9 explainability.
"""

from __future__ import annotations

from typing import Any, Dict


LANGUAGE_NAMES = {
    "en": "English",
    "ta": "Tamil",
    "hi": "Hindi",
}


def build_explanation_prompt(
    language: str,
    explanation_of: str,
    context: Dict[str, Any],
) -> str:
    """
    Build a Gemini prompt that returns a short plain-language explanation
    in the user's preferred language. Never invent legal outcomes or lawyer appointments.
    """
    lang_name = LANGUAGE_NAMES.get((language or "en").lower(), "English")
    safe_context = {
        k: v
        for k, v in context.items()
        if k
        in {
            "case_id",
            "priority",
            "priority_reason",
            "authority_name",
            "authority_type",
            "recommended_next_step",
            "state",
            "tracking_status",
            "sla_status",
            "case_type",
            "district",
            "reason",
        }
    }

    return f"""You are NyayaSetu, an access-to-justice assistant for India.
Write ONE short plain-language update in {lang_name} for a citizen or authorised family member.

Topic to explain: {explanation_of}
Structured context (JSON-like): {safe_context}

Hard rules:
- Do NOT claim a lawyer has been appointed.
- Do NOT predict case outcomes or win probabilities.
- Do NOT invent laws, courts, or phone numbers not present in the context.
- Keep it under 60 words.
- Suitable for SMS / dashboard notification.
- End with a reminder that this is informational assistance, not formal legal advice.

Return ONLY the message text, no markdown."""
