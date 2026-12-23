"""Phone number lookup using HMAC-SHA256."""

import hmac
import hashlib
from app.config import settings


def generate_phone_lookup_hash(phone: str) -> str:
    """
    Generate deterministic HMAC-SHA256 hash for phone number lookup.
    
    Uses secret key from settings to prevent rainbow table attacks.
    
    Args:
        phone: Phone number (e.g., "9876543210")
        
    Returns:
        Hex string (64 characters)
    """
    if not phone:
        raise ValueError("Phone number cannot be empty")
    
    # Normalize phone (remove spaces, dashes, etc.)
    normalized_phone = phone.strip().replace(" ", "").replace("-", "")
    
    # Generate HMAC-SHA256
    h = hmac.new(
        key=settings.secret_key.encode('utf-8'),
        msg=normalized_phone.encode('utf-8'),
        digestmod=hashlib.sha256
    )
    
    return h.hexdigest()
