"""
Validation Utilities
"""
import re
from app.core.constants import CNR_PATTERN, CNR_EXPECTED_LENGTH


def validate_cnr_format(cnr: str) -> bool:
    """
    Validate CNR string format (16 alphanumeric characters matching CNR regex pattern).
    """
    if not cnr or len(cnr.strip()) != CNR_EXPECTED_LENGTH:
        return False
    return bool(re.match(CNR_PATTERN, cnr.strip().upper()))
