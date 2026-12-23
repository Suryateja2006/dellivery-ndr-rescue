"""TMS API client with rate limiting and idempotency."""

import httpx
import asyncio
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
import logging
import uuid

from app.config import settings

logger = logging.getLogger(__name__)


class RateLimiter:
    """Rate limiter for TMS API (30 requests per minute)."""
    
    def __init__(self, max_requests_per_minute: int = 30):
        self.max_requests = max_requests_per_minute
        self.requests: List[datetime] = []
        self._lock = asyncio.Lock()
    
    async def acquire(self):
        """Wait until a request slot is available."""
        async with self._lock:
            now = datetime.utcnow()
            one_minute_ago = now - timedelta(minutes=1)
            
            # Remove requests older than 1 minute
            self.requests = [ts for ts in self.requests if ts > one_minute_ago]
            
            # If at capacity, wait
            if len(self.requests) >= self.max_requests:
                oldest_request = self.requests[0]
                wait_time = (oldest_request + timedelta(minutes=1, milliseconds=100) - now).total_seconds()
                if wait_time > 0:
                    logger.info(f"Rate limit reached, waiting {wait_time:.2f}s")
                    await asyncio.sleep(wait_time)
                    return await self.acquire()
            
            # Reserve slot
            self.requests.append(now)


class TMSClient:
    """
    TMS API client with rate limiting and error handling.
    
    Features:
    - Rate limiting (30 req/min)
    - Exponential backoff on 429/500
    - Idempotency key support
    - Automatic retries
    """
    
    def __init__(self):
        self.base_url = settings.tms_base_url
        self.api_key = settings.tms_api_key
        self.rate_limiter = RateLimiter(settings.tms_rate_limit_per_minute)
        self.client = httpx.AsyncClient(
            timeout=30.0,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
        )
    
    async def _request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict] = None,
        params: Optional[Dict] = None,
        idempotency_key: Optional[str] = None,
        retries: int = 3
    ) -> Dict[Any, Any]:
        """
        Make HTTP request to TMS API with rate limiting and retries.
        
        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint (e.g., "/v1/ndr")
            data: Request body (for POST/PUT)
            params: Query parameters
            idempotency_key: Idempotency key for write operations
            retries: Number of retries on failure
            
        Returns:
            Response data as dictionary
        """
        # Wait for rate limit slot
        await self.rate_limiter.acquire()
        
        url = f"{self.base_url}{endpoint}"
        headers = {}
        
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        
        for attempt in range(retries):
            try:
                response = await self.client.request(
                    method=method,
                    url=url,
                    json=data,
                    params=params,
                    headers=headers
                )
                
                # Success
                if response.status_code == 200:
                    return response.json()
                
                # Rate limit - exponential backoff
                if response.status_code == 429:
                    wait_time = 2 ** attempt
                    logger.warning(f"Rate limited (429), waiting {wait_time}s before retry {attempt + 1}/{retries}")
                    await asyncio.sleep(wait_time)
                    continue
                
                # Server error - retry
                if response.status_code >= 500:
                    wait_time = 2 ** attempt
                    logger.warning(f"Server error ({response.status_code}), waiting {wait_time}s before retry {attempt + 1}/{retries}")
                    await asyncio.sleep(wait_time)
                    continue
                
                # Client error - don't retry
                if response.status_code >= 400:
                    logger.error(f"Client error ({response.status_code}): {response.text}")
                    response.raise_for_status()
                
            except httpx.TimeoutException:
                logger.warning(f"Request timeout, attempt {attempt + 1}/{retries}")
                if attempt < retries - 1:
                    await asyncio.sleep(2 ** attempt)
                    continue
                raise
            
            except Exception as e:
                logger.error(f"Request failed: {e}")
                if attempt < retries - 1:
                    await asyncio.sleep(2 ** attempt)
                    continue
                raise
        
        raise Exception(f"Failed after {retries} retries")
    
    # NDR Endpoints
    
    async def get_ndr_events(self, page: int = 1, per_page: int = 50) -> Dict:
        """
        Get NDR events (paginated).
        
        Args:
            page: Page number (1-indexed)
            per_page: Items per page (max 50)
            
        Returns:
            {
                "data": [...],
                "pagination": {"page": 1, "per_page": 50, "total": 2000}
            }
        """
        return await self._request(
            method="GET",
            endpoint="/v1/ndr",
            params={"page": page, "per_page": per_page}
        )
    
    async def get_shipment(self, awb: str) -> Dict:
        """
        Get shipment details.
        
        Args:
            awb: Air Waybill number
            
        Returns:
            Shipment data
        """
        return await self._request(
            method="GET",
            endpoint=f"/v1/shipments/{awb}"
        )
    
    # Write Endpoints (require idempotency)
    
    async def reattempt(
        self,
        awb: str,
        date: str,
        slot: str,
        idempotency_key: Optional[str] = None
    ) -> Dict:
        """
        Schedule re-delivery attempt.
        
        Args:
            awb: Air Waybill number
            date: Delivery date (YYYY-MM-DD)
            slot: Time slot (morning, afternoon, evening)
            idempotency_key: Unique key for deduplication
            
        Returns:
            TMS response
        """
        if not idempotency_key:
            idempotency_key = str(uuid.uuid4())
        
        return await self._request(
            method="POST",
            endpoint=f"/v1/shipments/{awb}/reattempt",
            data={"date": date, "slot": slot},
            idempotency_key=idempotency_key
        )
    
    async def update_address(
        self,
        awb: str,
        address: Dict,
        idempotency_key: Optional[str] = None
    ) -> Dict:
        """
        Update delivery address.
        
        Args:
            awb: Air Waybill number
            address: {
                "line1": "...",
                "city": "...",
                "pincode": "..."
            }
            idempotency_key: Unique key for deduplication
            
        Returns:
            TMS response
        """
        if not idempotency_key:
            idempotency_key = str(uuid.uuid4())
        
        return await self._request(
            method="POST",
            endpoint=f"/v1/shipments/{awb}/address",
            data=address,
            idempotency_key=idempotency_key
        )
    
    async def convert_to_prepaid(
        self,
        awb: str,
        idempotency_key: Optional[str] = None
    ) -> Dict:
        """
        Convert COD order to prepaid.
        
        Args:
            awb: Air Waybill number
            idempotency_key: Unique key for deduplication
            
        Returns:
            TMS response
        """
        if not idempotency_key:
            idempotency_key = str(uuid.uuid4())
        
        return await self._request(
            method="POST",
            endpoint=f"/v1/shipments/{awb}/payment-mode",
            data={"payment_mode": "PREPAID"},
            idempotency_key=idempotency_key
        )
    
    async def confirm_rto(
        self,
        awb: str,
        idempotency_key: Optional[str] = None
    ) -> Dict:
        """
        Confirm Return to Origin.
        
        Args:
            awb: Air Waybill number
            idempotency_key: Unique key for deduplication
            
        Returns:
            TMS response
        """
        if not idempotency_key:
            idempotency_key = str(uuid.uuid4())
        
        return await self._request(
            method="POST",
            endpoint=f"/v1/shipments/{awb}/rto",
            data={},
            idempotency_key=idempotency_key
        )
    
    async def opt_out(
        self,
        awb: str,
        phone: str,
        idempotency_key: Optional[str] = None
    ) -> Dict:
        """
        Register customer opt-out (STOP request).
        
        Args:
            awb: Air Waybill number
            phone: Customer phone number
            idempotency_key: Unique key for deduplication
            
        Returns:
            TMS response
        """
        if not idempotency_key:
            idempotency_key = str(uuid.uuid4())
        
        return await self._request(
            method="POST",
            endpoint=f"/v1/shipments/{awb}/opt-out",
            data={"phone": phone},
            idempotency_key=idempotency_key
        )
    
    async def validate_pincode(self, pincode: str) -> Dict:
        """
        Validate pincode serviceability.
        
        Args:
            pincode: 6-digit pincode
            
        Returns:
            {
                "serviceable": true/false,
                "delivery_days": 2
            }
        """
        return await self._request(
            method="GET",
            endpoint=f"/v1/pincodes/{pincode}"
        )
    
    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()


# Global TMS client instance
_tms_client: Optional[TMSClient] = None


def get_tms_client() -> TMSClient:
    """Get or create TMS client instance."""
    global _tms_client
    if _tms_client is None:
        _tms_client = TMSClient()
    return _tms_client
