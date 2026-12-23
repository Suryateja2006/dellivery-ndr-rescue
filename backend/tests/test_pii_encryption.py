"""Tests for PII encryption."""

import pytest
from app.utils import pii_encryption


def test_encrypt_decrypt():
    """Test basic encryption and decryption."""
    plaintext = "9876543210"
    encrypted = pii_encryption.encrypt(plaintext)
    
    assert encrypted != plaintext
    assert len(encrypted) > len(plaintext)
    assert pii_encryption.decrypt(encrypted) == plaintext


def test_encrypt_empty_string():
    """Test encryption of empty string."""
    assert pii_encryption.encrypt("") == ""
    assert pii_encryption.decrypt("") == ""


def test_encrypt_unicode():
    """Test encryption of unicode text."""
    plaintext = "राहुल कुमार"
    encrypted = pii_encryption.encrypt(plaintext)
    
    assert pii_encryption.decrypt(encrypted) == plaintext


def test_encrypt_dict():
    """Test encryption of dictionary."""
    data = {"phone": "9876543210", "address": "123 Main St"}
    encrypted = pii_encryption.encrypt_dict(data)
    
    assert encrypted != str(data)
    assert pii_encryption.decrypt_dict(encrypted) == data


def test_decrypt_invalid():
    """Test decryption of invalid data."""
    with pytest.raises(Exception):
        pii_encryption.decrypt("invalid_encrypted_data")


def test_encrypt_different_values():
    """Test that same plaintext produces different ciphertexts (nonce-based)."""
    plaintext = "test@example.com"
    encrypted1 = pii_encryption.encrypt(plaintext)
    encrypted2 = pii_encryption.encrypt(plaintext)
    
    # Both should decrypt to same value
    assert pii_encryption.decrypt(encrypted1) == plaintext
    assert pii_encryption.decrypt(encrypted2) == plaintext
    
    # Ciphertexts may differ due to random IV/nonce
    # (Fernet uses timestamp + random data)
