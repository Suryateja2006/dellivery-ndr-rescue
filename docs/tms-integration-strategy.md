# TMS Integration Strategy

## Problem Statement

The TMS API has strict constraints that make naive polling impossible:

**Constraints:**
- Rate limit: **30 requests per minute**
- Pagination: **50 NDR events per page**
- Full dataset: **2,000 NDR events = 40 API requests**
- Webhook reliability: **Events can be dropped** (confirmed by TMS engineer)
- No incremental endpoint: **No `since` or `updated_at` filter available**

**Impossibility:** A complete scan of 2,000 events (40 requests) every 30 seconds would require 80 requests/minute, exceeding the 30 req/min limit by 2.6x.

## Proposed Strategy: Webhook-Primary with Polling Fallback

### Architecture Overview

```
TMS Webhook (primary)
    ↓
  New NDR arrives → Webhook notification → Process immediately
    ↓
  (If webhook dropped)
    ↓
Polling Job (every 5 minutes) → Scan for missed events → Process missed NDRs
    ↓
Database Deduplication Layer → Track processed NDR IDs → Prevent duplicate processing
```

### Component 1: Webhook Registration

**Endpoint:** `POST /v1/webhooks`

**Registration at Startup:**
```javascript
await tmsClient.registerWebhook({
  url: process.env.WEBHOOK_PUBLIC_URL  // e.g., https://app.dellivery.com/webhooks/ndr
});
```

**Webhook Handler:**
```python
# app/routers/webhooks.py
from fastapi import APIRouter, Request
from app.services.ndr_processor import process_ndr_event, is_ndr_processed, mark_ndr_processed

router = APIRouter()

@router.post("/webhooks/ndr")
async def handle_ndr_webhook(request: Request):
    """Handle incoming NDR webhook from TMS"""
    payload = await request.json()
    ndr_id = payload.get("ndr_id")
    awb = payload.get("awb")
    
    # Check if already processed (deduplication)
    if await is_ndr_processed(ndr_id):
        return {"status": "already_processed"}
    
    # Mark as processed
    await mark_ndr_processed(ndr_id, awb, source="webhook")
    
    # Process NDR event (create conversation, start AI agent)
    await process_ndr_event(payload)
    
    return {"status": "success"}
```

**Benefits:**
- Real-time notification (< 1 second latency)
- Zero polling requests for successfully delivered webhooks
- Meets 30-minute response SLA easily

**Risk Mitigation:**
- TMS engineer confirmed webhooks can drop events
- Polling fallback required to catch missed events

---

### Component 2: Polling Fallback (Every 5 Minutes)

**Frequency:** Every 5 minutes (12 times per hour)

**Rate Limit Budget:**
- 30 requests/minute = 30 requests available per 1-minute window
- Polling job runs every 5 minutes
- Each polling job can safely use up to 25 requests (leaving 5 req/min buffer for write operations)

**Polling Strategy:**

```python
# app/jobs/polling.py
# Scheduled via APScheduler, runs every 5 minutes

import httpx
from app.services.tms_client import TMSClient
from app.services.ndr_processor import is_ndr_processed, mark_ndr_processed, process_ndr_event

async def poll_ndr_events():
    """Poll TMS for new NDR events (fallback for missed webhooks)"""
    tms = TMSClient()
    page = 1
    max_pages = 25  # Rate limit budget
    
    while page <= max_pages:
        # Fetch one page of NDRs
        response = await tms.get_ndr_events(page=page, per_page=50)
        ndrs = response.get("data", [])
        
        if not ndrs:
            break  # No more events
        
        # Check each NDR for processing status
        all_processed = True
        for ndr in ndrs:
            ndr_id = ndr["ndr_id"]
            awb = ndr["awb"]
            
            if not await is_ndr_processed(ndr_id):
                # New NDR found
                all_processed = False
                await mark_ndr_processed(ndr_id, awb, source="polling")
                await process_ndr_event(ndr)
        
        # Early termination: if all NDRs on this page already processed, stop
        if all_processed:
            print(f"Polling stopped at page {page} - all NDRs already processed")
            break
        
        page += 1
    
    print(f"Polling completed - scanned {page} pages")
```

**Key Optimization:** Stop scanning as soon as we encounter a full page of already-processed NDRs (indicates we've caught up to previously seen events).

**Worst Case:**
- 25 requests per polling job = 1,250 NDRs scanned (25 pages × 50 events)
- If more than 1,250 new NDRs arrive in 5 minutes, some will be delayed to next polling cycle

**Realistic Case:**
- NDR arrival rate: ~2,000 NDRs per day = ~1.4 NDRs per minute = ~7 new NDRs per 5-minute cycle
- Polling scans page 1 (50 events), finds 7 new, processes them, stops after page 1
- **Cost: 1 request per polling cycle** (12 requests/hour, 288 requests/day)

---

### Component 3: Deduplication Layer

**Database Table: `processed_ndr_ids`**

```python
# app/models/processed_ndr.py
from sqlalchemy import Column, String, DateTime, Index
from sqlalchemy.sql import func
from app.database import Base

class ProcessedNDR(Base):
    __tablename__ = "processed_ndrs"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    ndr_id = Column(String(50), unique=True, nullable=False, index=True)
    awb = Column(String(50), nullable=False, index=True)
    processed_at = Column(DateTime, default=func.now(), nullable=False, index=True)
    source = Column(String(20), nullable=False)  # "webhook" or "polling"
```

**Deduplication Logic:**

```python
# app/services/ndr_processor.py
from app.models import ProcessedNDR
from app.database import get_db

async def is_ndr_processed(ndr_id: str) -> bool:
    """Check if NDR has already been processed"""
    db = next(get_db())
    existing = db.query(ProcessedNDR).filter(
        ProcessedNDR.ndr_id == ndr_id
    ).first()
    return existing is not None

async def mark_ndr_processed(ndr_id: str, awb: str, source: str):
    """Mark NDR as processed"""
    db = next(get_db())
    processed_ndr = ProcessedNDR(
        ndr_id=ndr_id,
        awb=awb,
        source=source
    )
    db.add(processed_ndr)
    db.commit()
```

**Benefit:** Both webhook and polling can safely call these functions. Duplicate events (from webhook + polling) are automatically deduplicated.

---

### Component 4: Rate Limit Protection

**Global Rate Limiter (Python):**

```python
# app/middleware/rate_limiter.py
import asyncio
from datetime import datetime, timedelta
from typing import List

class TMSRateLimiter:
    def __init__(self, max_requests_per_minute: int = 30):
        self.max_requests_per_minute = max_requests_per_minute
        self.requests: List[datetime] = []
        self._lock = asyncio.Lock()
    
    async def wait_for_slot(self):
        """Wait until a request slot is available"""
        async with self._lock:
            now = datetime.utcnow()
            one_minute_ago = now - timedelta(minutes=1)
            
            # Remove requests older than 1 minute
            self.requests = [ts for ts in self.requests if ts > one_minute_ago]
            
            # If at capacity, wait until oldest request expires
            if len(self.requests) >= self.max_requests_per_minute:
                oldest_request = self.requests[0]
                wait_time = (oldest_request + timedelta(minutes=1, milliseconds=100) - now).total_seconds()
                if wait_time > 0:
                    await asyncio.sleep(wait_time)
                return await self.wait_for_slot()  # Retry
            
            # Reserve slot
            self.requests.append(now)

# Usage in TMS client
rate_limiter = TMSRateLimiter()

async def tms_api_call(method: str, url: str, **kwargs):
    await rate_limiter.wait_for_slot()
    async with httpx.AsyncClient() as client:
        response = await client.request(method, url, **kwargs)
        return response
```

**Benefit:** Prevents 429 errors, ensures we never exceed 30 req/min across all concurrent operations.

---

### Component 5: Recovery from Missed Webhooks

**Scenario:** TMS sends webhook, but our server is down or webhook is dropped.

**Detection:**
- Polling job runs every 5 minutes
- Discovers NDRs with `attempted_at` timestamp > last polling run timestamp
- These NDRs were never processed (not in `processed_ndr_ids` table)

**Recovery:**
- Process these NDRs immediately
- Mark as `source: "polling"` in database
- Start conversations with customers

**Latency:**
- Worst case: 5-minute delay (between polling cycles)
- Still within 30-minute response SLA
- If critical, reduce polling frequency to every 2 minutes (60 requests/hour, 1 request per cycle = within rate limit)

---

## Trade-offs and Limitations

### Trade-off 1: Webhook Reliability vs Polling Frequency

**Option A: Webhook-primary (implemented)**
- Pro: Real-time processing (< 1 second)
- Pro: Minimal polling requests (1 per 5 minutes)
- Con: Relies on TMS webhook reliability
- Con: 5-minute delay for missed webhooks

**Option B: Aggressive polling (every 1 minute)**
- Pro: Faster recovery from missed webhooks (1 min delay)
- Con: 60 requests/hour for polling alone (leaves less budget for writes)
- Con: Still cannot scan full 2,000 events (would need 40 requests)

**Decision:** Webhook-primary is optimal. 5-minute delay for missed webhooks is acceptable given 30-minute SLA.

---

### Trade-off 2: Polling Depth vs Rate Limit

**Current:** Scan up to 25 pages (1,250 NDRs) per polling cycle

**Limitation:** If > 1,250 NDRs arrive between polling cycles (burst scenario), some will be delayed to next cycle.

**Realistic Assessment:**
- 2,000 NDRs per day = ~83 NDRs per hour = ~7 NDRs per 5-minute cycle
- Burst scenario: Unlikely in production (NDRs arrive gradually throughout day)
- If burst occurs: Next polling cycle (5 minutes later) will catch remaining NDRs

**Mitigation for Production:**
- Monitor polling lag metric (oldest unprocessed NDR age)
- If lag exceeds threshold, trigger manual reconciliation job
- Alert operations team

---

### Trade-off 3: 30-Minute Response SLA vs Polling Frequency

**SLA:** Contact customer within 30 minutes of failed delivery attempt

**Webhook-primary:** Meets SLA (< 1 second latency)

**Polling fallback:** Worst case 5-minute delay still meets SLA (< 30 minutes)

**Edge case:** If webhook fails AND customer doesn't respond in first polling cycle, total delay = 5 minutes. Still within SLA.

---

### Limitation 1: No Incremental Polling

TMS does not provide:
- `GET /v1/ndr?since=<timestamp>`
- `GET /v1/ndr?updated_at_gt=<timestamp>`

**Impact:** Cannot efficiently fetch only "new" NDRs. Must scan from page 1 each time.

**Mitigation:** Stop scanning once we hit already-processed NDRs (early termination optimization).

---

### Limitation 2: Rate Limit Applies to All Operations

30 req/min budget must be shared across:
- Polling (1 request per 5 minutes = 12 requests/hour)
- Shipment details fetches (may be needed for enrichment)
- Pincode validation (address update flow)
- TMS writes (reattempt, address, prepaid, RTO, opt-out)

**Budget Allocation:**
- Polling: 12 req/hour (40%)
- Writes: 10 req/hour (33%)
- Reads (shipment details, pincode): 8 req/hour (27%)

**Realistic Load:**
- 1,400 conversations/day (70% response rate on 2,000 NDRs)
- ~58 conversations/hour
- Each conversation: 1 write + 0.3 reads (address updates need pincode validation)
- Total: 58 writes + 17 reads = 75 req/hour **EXCEEDS LIMIT**

**Critical Issue Identified:**
If all NDR processing happens during peak hours (e.g., 10 AM - 12 PM), rate limit will be exceeded.

**Mitigation Required:**
- Queue TMS write operations
- Process queue with rate limiting (max 30 req/min)
- Accept that some TMS writes will be delayed by 1-2 minutes during peak load
- Operations dashboard shows "pending TMS write" status
- Customer still receives confirmation message (write happens asynchronously)

---

## Recommended Implementation

### Phase 1: Webhook + Basic Polling (Milestone 3)

1. Register webhook at application startup
2. Implement webhook handler with deduplication
3. Implement polling job (every 5 minutes, scan page 1 only)
4. Implement `processed_ndr_ids` table
5. Implement global rate limiter

**Acceptance Criteria:**
- Webhook successfully receives NDR events
- Polling catches missed webhooks within 5 minutes
- No duplicate conversations created
- Rate limiter prevents 429 errors

---

### Phase 2: Optimized Polling (Milestone 4)

1. Extend polling to scan up to 25 pages (early termination on all-processed page)
2. Add polling lag metric (oldest unprocessed NDR age)
3. Implement write operation queue with rate limiting
4. Add dashboard indicator for "pending TMS write"

**Acceptance Criteria:**
- Polling recovers from missed webhooks even during bursts
- TMS writes queued and processed within rate limit
- Dashboard shows TMS write status

---

### Phase 3: Monitoring & Alerting (Milestone 8)

1. Prometheus metrics:
   - `ndr_webhook_received_total`
   - `ndr_polling_discovered_total`
   - `ndr_polling_lag_seconds` (oldest unprocessed NDR)
   - `tms_rate_limit_wait_seconds`
2. Grafana dashboard for TMS integration health
3. Alerts:
   - Polling lag > 10 minutes (indicates webhook + polling both failing)
   - Rate limit wait time > 5 seconds (indicates overload)

---

## Realistic Polling Frequency

**Question:** Can we poll more frequently than every 5 minutes?

**Analysis:**

| Polling Frequency | Requests/Hour | Rate Limit Used | Available for Writes | Recovery Latency |
|-------------------|---------------|-----------------|---------------------|------------------|
| Every 30 seconds  | 120           | 67%             | 10 req/hour (33%)   | 30 seconds       |
| Every 1 minute    | 60            | 33%             | 20 req/hour (67%)   | 1 minute         |
| Every 2 minutes   | 30            | 17%             | 50 req/hour (83%)   | 2 minutes        |
| Every 5 minutes   | 12            | 7%              | 68 req/hour (93%)   | 5 minutes        |

**Recommendation:** Every 5 minutes (implemented). Webhook handles real-time, polling is only for recovery.

**Alternative for High-Reliability:** Every 2 minutes if webhooks prove extremely unreliable in production. Still leaves 83% of rate limit budget for writes.

---

## Summary

**Primary Strategy:** Webhook-driven with polling fallback
**Polling Frequency:** Every 5 minutes
**Rate Limit Protection:** Global rate limiter (30 req/min)
**Deduplication:** Database-backed processed_ndr_ids tracking
**Recovery Latency:** < 5 minutes for missed webhooks (within 30-min SLA)
**Write Queue:** Required to handle peak loads without exceeding rate limit

**Key Insight:** Attempting to poll entire dataset frequently is impossible given rate limits. Webhook-primary architecture is not just optimal—it's mandatory for meeting the 30-minute response SLA.
