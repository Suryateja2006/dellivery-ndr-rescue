"""Tests for PII masking."""

import pytest
from app.utils import pii_masker


def test_mask_phone_number():
    """Test masking of phone number."""
    text = "My phone is 9876543210"
    masked, token_map = pii_masker.mask_message(text)
    
    assert "<PHONE_TOKEN_1>" in masked
    assert "9876543210" not in masked
    assert token_map["<PHONE_TOKEN_1>"] == "9876543210"


def test_unmask_phone_number():
    """Test unmasking of phone number."""
    text = "My phone is 9876543210"
    masked, token_map = pii_masker.mask_message(text)
    unmasked = pii_masker.unmask_message(masked, token_map)
    
    assert unmasked == text


def test_mask_multiple_phones():
    """Test masking multiple phone numbers."""
    text = "Call 9876543210 or 9123456789"
    masked, token_map = pii_masker.mask_message(text)
    
    assert "<PHONE_TOKEN_1>" in masked
    assert "<PHONE_TOKEN_2>" in masked
    assert "9876543210" not in masked
    assert "9123456789" not in masked
    assert len(token_map) == 2


def test_mask_pincode():
    """Test masking of pincode."""
    text = "My pincode is 560001"
    masked, token_map = pii_masker.mask_message(text)
    
    assert "<PINCODE_TOKEN_1>" in masked
    assert "560001" not in masked
    assert token_map["<PINCODE_TOKEN_1>"] == "560001"


def test_mask_no_pii():
    """Test text with no PII."""
    text = "Hello, how are you?"
    masked, token_map = pii_masker.mask_message(text)
    
    assert masked == text
    assert len(token_map) == 0


def test_has_pii():
    """Test PII detection."""
    assert pii_masker.has_pii("My phone is 9876543210") == True
    assert pii_masker.has_pii("My pincode is 560001") == True
    assert pii_masker.has_pii("Hello, how are you?") == False


def test_mask_with_existing_map():
    """Test masking with existing token map."""
    text1 = "My phone is 9876543210"
    masked1, token_map = pii_masker.mask_message(text1)
    
    text2 = "Call me at 9876543210"
    masked2, token_map2 = pii_masker.mask_message(text2, token_map)
    
    # Same phone should use same token
    assert "<PHONE_TOKEN_1>" in masked2
    assert len(token_map2) == 1  # No new tokens added
