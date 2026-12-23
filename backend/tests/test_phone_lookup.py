"""Tests for phone lookup hashing."""

import pytest
from app.utils import generate_phone_lookup_hash


def test_generate_hash():
    """Test hash generation."""
    phone = "9876543210"
    hash1 = generate_phone_lookup_hash(phone)
    
    assert len(hash1) == 64  # SHA-256 produces 64 hex characters
    assert hash1.isalnum()


def test_deterministic():
    """Test that same phone produces same hash."""
    phone = "9876543210"
    hash1 = generate_phone_lookup_hash(phone)
    hash2 = generate_phone_lookup_hash(phone)
    
    assert hash1 == hash2


def test_different_phones():
    """Test that different phones produce different hashes."""
    hash1 = generate_phone_lookup_hash("9876543210")
    hash2 = generate_phone_lookup_hash("9123456789")
    
    assert hash1 != hash2


def test_whitespace_normalization():
    """Test that whitespace is normalized."""
    hash1 = generate_phone_lookup_hash("9876543210")
    hash2 = generate_phone_lookup_hash(" 9876543210 ")
    hash3 = generate_phone_lookup_hash("987-654-3210")
    
    assert hash1 == hash2  # Spaces trimmed
    assert hash1 == hash3  # Dashes removed


def test_empty_phone():
    """Test empty phone raises error."""
    with pytest.raises(ValueError):
        generate_phone_lookup_hash("")
