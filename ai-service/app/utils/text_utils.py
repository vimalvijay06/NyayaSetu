"""
Text Utilities
"""

def sanitize_text(text: str) -> str:
    """Clean extra spaces and non-printable characters."""
    if not text:
        return ""
    return " ".join(text.split())
