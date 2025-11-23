"""Utility validators (email validation as example)."""
import re
EMAIL_RE = re.compile(r"[^@]+@[^@]+\.[^@]+")

def is_email(addr: str) -> bool:
    return bool(EMAIL_RE.match(addr or ''))
