"""Tests for TMS client."""

import pytest
from unittest.mock import AsyncMock, patch
from app.services.tms_client import TMSClient


@pytest.mark.asyncio
async def test_rate_limiter_allows_requests():
    """Test that rate limiter allows requests within limit."""
    tms = TMSClient()
    
    # Should be able to make 30 requests
    for i in range(5):
        await tms.rate_limiter.acquire()
    
    # Should have 5 requests in history
    assert len(tms.rate_limiter.requests) == 5


@pytest.mark.asyncio
@patch('app.services.tms_client.httpx.AsyncClient.request')
async def test_get_ndr_events(mock_request):
    """Test fetching NDR events."""
    # Mock response
    mock_request.return_value = AsyncMock(
        status_code=200,
        json=lambda: {
            "data": [
                {
                    "ndr_id": "NDR123",
                    "awb": "DLVXXX",
                    "reason_code": "CUSTOMER_NOT_REACHABLE"
                }
            ],
            "pagination": {"page": 1, "per_page": 50, "total": 1}
        }
    )
    
    tms = TMSClient()
    result = await tms.get_ndr_events(page=1, per_page=50)
    
    assert "data" in result
    assert len(result["data"]) == 1
    assert result["data"][0]["ndr_id"] == "NDR123"


@pytest.mark.asyncio
@patch('app.services.tms_client.httpx.AsyncClient.request')
async def test_reattempt(mock_request):
    """Test reattempt scheduling."""
    mock_request.return_value = AsyncMock(
        status_code=200,
        json=lambda: {"success": True, "message": "Reattempt scheduled"}
    )
    
    tms = TMSClient()
    result = await tms.reattempt(
        awb="DLVXXX",
        date="2024-01-15",
        slot="morning",
        idempotency_key="test-key"
    )
    
    assert result["success"] == True


@pytest.mark.asyncio
async def test_client_close():
    """Test client closes cleanly."""
    tms = TMSClient()
    await tms.close()
    # Should not raise error
