"""PII masking for LLM calls."""

import re
import uuid
from typing import Dict, Tuple
import logging

logger = logging.getLogger(__name__)


class PIIMasker:
    """
    Mask PII in customer messages before sending to LLM.
    
    Strategy: Replace PII with tokens like <PHONE_TOKEN_1>, <NAME_TOKEN_1>, etc.
    Store token map in database, replace tokens back before TMS write.
    """
    
    # Regex patterns for PII detection
    PHONE_PATTERN = re.compile(r'\b[6-9]\d{9}\b')  # Indian mobile numbers
    PINCODE_PATTERN = re.compile(r'\b\d{6}\b')  # 6-digit pincodes
    
    def mask_message(self, text: str, existing_map: Dict[str, str] = None) -> Tuple[str, Dict[str, str]]:
        """
        Mask PII in customer message.
        
        Args:
            text: Customer message text
            existing_map: Existing token map from previous messages
            
        Returns:
            Tuple of (masked_text, updated_token_map)
        """
        token_map = existing_map.copy() if existing_map else {}
        masked_text = text
        
        # Mask phone numbers
        phones = self.PHONE_PATTERN.findall(text)
        for phone in phones:
            if phone not in token_map.values():
                token_key = f"<PHONE_TOKEN_{len([k for k in token_map if k.startswith('<PHONE_TOKEN_')]) + 1}>"
                token_map[token_key] = phone
            else:
                # Find existing token
                token_key = [k for k, v in token_map.items() if v == phone and k.startswith('<PHONE_TOKEN_')][0]
            
            masked_text = masked_text.replace(phone, token_key, 1)
        
        # Mask pincodes
        pincodes = self.PINCODE_PATTERN.findall(masked_text)
        for pincode in pincodes:
            # Skip if it's already been replaced with a phone token
            if '<PHONE_TOKEN_' in masked_text and pincode in masked_text:
                continue
            
            if pincode not in token_map.values():
                token_key = f"<PINCODE_TOKEN_{len([k for k in token_map if k.startswith('<PINCODE_TOKEN_')]) + 1}>"
                token_map[token_key] = pincode
            else:
                token_key = [k for k, v in token_map.items() if v == pincode and k.startswith('<PINCODE_TOKEN_')][0]
            
            masked_text = masked_text.replace(pincode, token_key, 1)
        
        return masked_text, token_map
    
    def unmask_message(self, text: str, token_map: Dict[str, str]) -> str:
        """
        Replace tokens with actual PII values.
        
        Args:
            text: Masked text with tokens
            token_map: Token → PII value mapping
            
        Returns:
            Original text with PII restored
        """
        unmasked_text = text
        
        for token, value in token_map.items():
            unmasked_text = unmasked_text.replace(token, value)
        
        return unmasked_text
    
    def has_pii(self, text: str) -> bool:
        """
        Check if text contains PII patterns.
        
        Args:
            text: Text to check
            
        Returns:
            True if PII detected, False otherwise
        """
        if self.PHONE_PATTERN.search(text):
            return True
        if self.PINCODE_PATTERN.search(text):
            return True
        
        return False


# Global instance
pii_masker = PIIMasker()
