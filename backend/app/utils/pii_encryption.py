"""PII encryption and decryption using Fernet."""

from cryptography.fernet import Fernet
from app.config import settings
import logging

logger = logging.getLogger(__name__)


class PIIEncryption:
    """Service for encrypting and decrypting PII fields."""
    
    def __init__(self):
        """Initialize Fernet cipher with encryption key from settings."""
        self.cipher = Fernet(settings.encryption_key.encode())
    
    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt plaintext string.
        
        Args:
            plaintext: String to encrypt
            
        Returns:
            Base64-encoded encrypted string
        """
        if not plaintext:
            return ""
        
        encrypted_bytes = self.cipher.encrypt(plaintext.encode('utf-8'))
        return encrypted_bytes.decode('utf-8')
    
    def decrypt(self, encrypted: str) -> str:
        """
        Decrypt encrypted string.
        
        Args:
            encrypted: Base64-encoded encrypted string
            
        Returns:
            Decrypted plaintext string
        """
        if not encrypted:
            return ""
        
        try:
            decrypted_bytes = self.cipher.decrypt(encrypted.encode('utf-8'))
            return decrypted_bytes.decode('utf-8')
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            raise ValueError("Failed to decrypt PII field")
    
    def encrypt_dict(self, data: dict) -> str:
        """
        Encrypt a dictionary as JSON.
        
        Args:
            data: Dictionary to encrypt
            
        Returns:
            Base64-encoded encrypted JSON string
        """
        import json
        
        if not data:
            return ""
        
        json_str = json.dumps(data)
        return self.encrypt(json_str)
    
    def decrypt_dict(self, encrypted: str) -> dict:
        """
        Decrypt a JSON dictionary.
        
        Args:
            encrypted: Base64-encoded encrypted JSON string
            
        Returns:
            Decrypted dictionary
        """
        import json
        
        if not encrypted:
            return {}
        
        json_str = self.decrypt(encrypted)
        return json.loads(json_str)


# Global instance
pii_encryption = PIIEncryption()
