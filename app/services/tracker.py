"""Tracking utilities: generate tracking IDs and URLs."""
import uuid
from config import Config

def generate_tracking_id():
    """Return a UUID4 string used as a tracking id."""
    return str(uuid.uuid4())

def build_tracking_url(tracking_id: str):
    """Construct a full tracking URL using app config."""
    base = Config.TRACKING_BASE_URL.rstrip("/")
    return f"{base}/{tracking_id}"
