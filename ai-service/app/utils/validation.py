"""
Validation Utilities
"""
import re
from typing import Optional
from app.core.constants import CNR_PATTERN, CNR_EXPECTED_LENGTH


def normalize_cnr(cnr: Optional[str]) -> Optional[str]:
    """
    Clean and normalize CNR string (remove spaces, hyphens, non-alphanumeric, convert to uppercase).
    Example: "tn-ch-01-001234-2026" -> "TNCH010012342026"
    """
    if not cnr:
        return None
    cleaned = re.sub(r"[^A-Za-z0-9]", "", cnr).strip().upper()
    return cleaned if cleaned else None


def validate_cnr_format(cnr: str) -> bool:
    """
    Validate CNR string format (16 alphanumeric characters matching CNR regex pattern).
    """
    normalized = normalize_cnr(cnr)
    if not normalized or len(normalized) != CNR_EXPECTED_LENGTH:
        return False
    return bool(re.match(CNR_PATTERN, normalized))
