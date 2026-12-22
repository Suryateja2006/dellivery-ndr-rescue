# Project Changelog & Development Notes

This document tracks milestone progress, design decisions, and technical changes made during development.

---

## Milestone 1: Discovery & Requirements Analysis ✅ COMPLETE

**Status:** Approved and complete  
**Duration:** Initial analysis phase  
**Deliverables:** 7 documentation files analyzing requirements, dataset, and architecture decisions

---

### What Was Delivered

**Core Documentation:**
1. **docs/discovery.md** — 2-page business discovery document
   - Users, existing workflow, business problems
   - Success metrics, scope, risks
   - Open questions requiring clarification

2. **docs/dataset-analysis.md** — Dataset deep dive
   - Analysis of 2,000 NDR events (reason codes, brands, distribution)
   - Analysis of 300 sample conversations (languages, action types, edge cases)
   - Recommendations for implementation

3. **docs/conversation-flows.md** — Conversation patterns and state machine
   - 8 conversation flow patterns identified
   - Explicit state machine design
   - Edge case handling rules

4. **docs/requirements-clarification.md** — 12 open questions with recommendations
   - Critical decisions needed
   - Assumptions documented
   - Preliminary cost estimate with disclaimers

5. **docs/tms-integration-strategy.md** — TMS polling strategy
   - Rate limit analysis (30 req/min constraint)
   - Webhook-primary + polling fallback architecture
   - Realistic polling frequency: every 5 minutes

6. **docs/customer-reminder-strategy.md** — Reminder limitations
   - In-app reminders only (no SMS/WhatsApp in pilot)
   - Delivery limitations for disconnected customers
   - Escalation fallback to operations team

7. **README.md** — Project overview and quick start guide

---

### Key Findings

#### 1. TMS Rate Limit Constraint (CRITICAL)

**Problem:** TMS API has 30 requests/minute rate limit. Polling 2,000 NDR events (40 pages at 50/page) every 30 seconds would require 80 req/min = **2.6x over limit**.

**Solution:**
- **Primary:** Webhooks for real-time NDR notifications (0 requests in steady state)
- **Fallback:** Poll every 5 minutes to catch missed webhooks (12 req/hour = 7% of rate limit)
- **Deduplication:** Database tracks processed NDR IDs
- **Recovery latency:** < 5 minutes for missed webhooks (within 30-min SLA)

**Trade-offs documented:** Webhook reliability vs polling frequency, rate limit budget allocation

---

#### 2. Customer Reminder Scope Clarification

**Problem:** Pilot scope is web chat only (no SMS/WhatsApp integration).

**In-App Reminders Work When:**
- ✅ Customer has browser open → Real-time delivery via WebSocket
- ⚠️ Customer reopens chat later → Sees reminder in conversation history
- ❌ Customer never opens chat → Reminder exists in DB but never delivered

**Fallback:** Escalate to operations after 2 hours → Manual phone call

**Critical Gap:** Without SMS integration, customers who never open chat won't see any messages.

---

#### 3. Cost Estimation (Preliminary & Unverified)

**Estimate:** ₹3.1 per rescued shipment (69% under ₹10 target)

**⚠️ Important:** Preliminary estimate only, based on untested assumptions:
- 70% customer response rate (may be lower if customers don't open chat)
- 4 LLM calls per conversation (may vary 3-6)
- 500+200 tokens per call (depends on prompt engineering)
- 60% rescue rate (unknown until pilot)

**Confidence:** Low — Must be validated with actual token usage tracking in pilot week 1

**Monitoring Required:**
- Track actual token usage per conversation
- Measure daily LLM API spend
- Calculate real cost per rescue
- Optimize if costs approach ₹10 target

---

#### 4. Dataset Insights

**NDR Events (2,000 total):**
- 37.9% CUSTOMER_NOT_REACHABLE (most common)
- 23.1% ADDRESS_ISSUE
- 13.5% FUTURE_DELIVERY_REQUESTED
- 13.3% CUSTOMER_REFUSED
- 12.3% COD_NOT_READY

**Sample Conversations (300 total):**
- Languages: 31% English, 29% Hinglish, 23% Hindi, 16% Tamil
- Action types: reattempt (32%), address_update (18%), prepaid (10%), rto (9%), no_reply (7%), close_politely (7%), redirect (6%), no_promise (6%), opt_out (5%)
- Edge cases: 11 invalid pincode scenarios, 21 no-reply scenarios

**Key Insight:** 70% of customers communicate in Indian languages. Robust multilingual support is mandatory.

---

### Corrections Applied During Milestone 1

#### Issue 1: Polling Strategy (CRITICAL FIX)
- **Problem:** Original claimed "polling every 30 seconds" but this is mathematically impossible given rate limits
- **Fix:** Redesigned as webhook-primary with 5-minute polling fallback
- **Document:** Created `docs/tms-integration-strategy.md` with comprehensive rate limit analysis

#### Issue 2: Customer Reminders (SCOPE CLARIFICATION)
- **Problem:** Implied reminders could reach customers who closed browser
- **Fix:** Clarified web chat only, explained delivery limitations
- **Document:** Created `docs/customer-reminder-strategy.md`

#### Issue 3: Cost Estimation (DISCLAIMER ADDED)
- **Problem:** Presented ₹3.6 as "verified result"
- **Fix:** Added comprehensive disclaimers, documented assumptions and risk factors
- **Document:** Updated `docs/requirements-clarification.md`

#### Issue 4: Discovery Document Length (CONDENSED)
- **Problem:** 1,669 words ≈ 4 pages (exceeded 2-page requirement)
- **Fix:** Condensed to ~950 words ≈ 2 pages
- **Document:** Updated `docs/discovery.md`

#### Issue 5: Requirements Count (VERIFIED)
- **Status:** Confirmed 12 questions numbered 1-12 consistently across all documents

---

### Technology Stack Decision

**Backend changed from Node.js to Python per stakeholder preference.**

| Component | Decision | Reason |
|-----------|----------|--------|
| **Backend Runtime** | Python 3.11+ | Stakeholder preference |
| **Backend Framework** | FastAPI | Async-native, automatic OpenAPI docs, Pydantic validation |
| **ORM** | SQLAlchemy | Python ORM standard, mature ecosystem |
| **WebSockets** | FastAPI WebSockets | Built-in support, no separate library needed |
| **HTTP Client** | httpx | Async HTTP for TMS API calls |
| **Testing** | pytest + httpx | Python testing standard |
| **Frontend** | React + Vite + JavaScript + Tailwind | Unchanged |
| **Database** | PostgreSQL | Unchanged |
| **LLM** | OpenAI GPT-4o | Recommended (provider-agnostic design) |

**Why FastAPI:**
- Async/await native (excellent for concurrent TMS API calls, WebSocket connections)
- Automatic OpenAPI documentation (critical for evaluation endpoint verification)
- Pydantic data validation (perfect for TMS request/response schemas)
- Built-in WebSocket support (no need for Socket.IO server-side)
- Production-ready performance (comparable to Node.js)

**All architecture decisions remain valid:**
- TMS integration strategy ✅
- Rate limiting approach ✅
- Conversation state machine ✅
- Customer reminder strategy ✅
- Cost estimation approach ✅

---

### Open Questions (12)

See `docs/requirements-clarification.md` for detailed analysis.

**Critical (need decisions):**
1. Customer Chat Access — How do customers reach the web chat? (Recommended: manual AWB entry for pilot)
2. LLM Provider — OpenAI GPT-4o vs Anthropic Claude vs other? (Recommended: OpenAI GPT-4o)
3. PII Masking — Token replacement vs redaction? (Recommended: token replacement)

**Medium (can use defaults):**
4. Conversation Timeout — 2 hours recommended
5. Reminder Timing — 1 hour recommended
6. Human Takeover UI — Unified interface recommended
7. Brand Policies — Uniform for pilot
8. Authentication — API key for pilot

**Low/Answered:**
9. Webhook vs Polling — **Answered:** Webhook-primary with polling fallback
10. Date Parsing — IST timezone recommended
11. TMS Reconciliation — Poll shipment status on uncertain writes
12. Deployment — Local + Docker for pilot

---

### Validation Checklist

✅ **Dataset Analyzed:** 2,000 NDR events, 300 conversations with gold outcomes  
✅ **Client Brief Reviewed:** Business problems, success metrics, constraints captured  
✅ **Kickoff Transcript Analyzed:** TMS constraints, rate limits, compliance requirements  
✅ **Discovery Document:** 2 pages, all mandatory sections present  
✅ **TMS Polling Strategy:** Realistic (webhook-primary, 5-min polling fallback)  
✅ **Customer Reminders:** Scope clarified (web chat only, no SMS)  
✅ **Cost Estimation:** Properly disclaimed as preliminary, assumptions documented  
✅ **Requirements Count:** 12 questions numbered and consistent  
✅ **Ambiguities Identified:** 12 open questions with recommendations  
✅ **Risks Documented:** Critical risks identified with mitigations  

---

### Project Structure After Milestone 1

```
IndiaAiOpen/
├── docs/
│   ├── discovery.md                  ✅ 2-page business discovery
│   ├── dataset-analysis.md           ✅ Dataset deep dive
│   ├── conversation-flows.md         ✅ Conversation patterns
│   ├── requirements-clarification.md ✅ 12 open questions
│   ├── tms-integration-strategy.md   ✅ TMS polling strategy
│   └── customer-reminder-strategy.md ✅ Reminder limitations
├── 1797841775583-dellivery_pack_v1.1/ (pilot dataset)
│   ├── client_brief.md
│   ├── kickoff_transcript.md
│   ├── ndr_events.jsonl              (2,000 events)
│   ├── sample_conversations.jsonl    (300 conversations)
│   └── README.md
├── README.md                         ✅ Project overview
├── CHANGELOG.md                      ✅ This file
└── .gitignore                        ✅ Git ignore rules
```

**No application code written yet** — Milestone 1 was pure discovery and requirements analysis.

---

## Code Examples (Python + FastAPI)

### Rate Limiter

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
                return await self.wait_for_slot()
            
            # Reserve slot
            self.requests.append(now)
```

### Polling Job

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
        response = await tms.get_ndr_events(page=page, per_page=50)
        ndrs = response.get("data", [])
        
        if not ndrs:
            break
        
        all_processed = True
        for ndr in ndrs:
            ndr_id = ndr["ndr_id"]
            awb = ndr["awb"]
            
            if not await is_ndr_processed(ndr_id):
                all_processed = False
                await mark_ndr_processed(ndr_id, awb, source="polling")
                await process_ndr_event(ndr)
        
        # Early termination optimization
        if all_processed:
            print(f"Polling stopped at page {page} - all NDRs processed")
            break
        
        page += 1
```

### Webhook Handler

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
    
    # Deduplication
    if await is_ndr_processed(ndr_id):
        return {"status": "already_processed"}
    
    # Mark as processed
    await mark_ndr_processed(ndr_id, awb, source="webhook")
    
    # Process NDR event
    await process_ndr_event(payload)
    
    return {"status": "success"}
```

### Database Models

```python
# app/models/conversation.py
from sqlalchemy import Column, String, DateTime, Enum
from sqlalchemy.sql import func
from app.database import Base
import enum
import uuid

class ConversationStatus(enum.Enum):
    ACTIVE = "active"
    WAITING_FOR_REPLY = "waiting_for_reply"
    REMINDER_SENT = "reminder_sent"
    ESCALATED = "escalated"
    RESOLVED = "resolved"
    CLOSED = "closed"

class Conversation(Base):
    __tablename__ = "conversations"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    awb = Column(String(50), unique=True, nullable=False, index=True)
    status = Column(Enum(ConversationStatus), nullable=False, default=ConversationStatus.ACTIVE)
    reminder_sent_at = Column(DateTime, nullable=True)
    escalated_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
```

---

## Next Steps

**Milestone 2: System Architecture & Database Design** (Upcoming)

Will design:
1. System architecture diagram (backend modules, frontend pages, integrations)
2. Database schema (SQLAlchemy models for all entities)
3. API contracts (REST endpoints, WebSocket events, evaluation endpoints)
4. Conversation state machine (explicit state transitions)
5. AI agent orchestration flow (LLM integration points vs deterministic logic)

**Estimated Duration:** 1 day

**Deliverables:**
- `docs/architecture.md` — System design document with diagrams
- `docs/database-schema.md` — SQLAlchemy schema with rationale
- `docs/api-contracts.md` — Endpoint specifications

---

## Development Environment Setup (Future)

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

**Docker Compose:**
```bash
docker-compose up --build
```

---

## Contributing Guidelines (Future)

TBD after Milestone 2 architecture design.

---

## License

TBD

---

**Last Updated:** Milestone 1 Complete  
**Current Phase:** Awaiting approval to begin Milestone 2
