"""
Date Utilities
"""
from datetime import datetime, date
from typing import Optional


def parse_date(date_str: str) -> Optional[date]:
    """Parse common ISO or Indian date strings safely."""
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue
    return None
