"""Helper utilities for rendering email templates and validating addresses."""
import re
from jinja2 import Template

EMAIL_REGEX = re.compile(r"[^@]+@[^@]+\.[^@]+")

def is_valid_email(email: str) -> bool:
    """Very simple email validation. For production use a robust validator."""
    return bool(EMAIL_REGEX.match(email))

def render_template_string(template_str: str, context: dict) -> str:
    """Render a Jinja2 template string with provided context."""
    template = Template(template_str)
    return template.render(**context)
