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

## Milestone 2: System Architecture & Database Design ✅ COMPLETE (WITH CORRECTIONS)

**Status:** Complete with comprehensive architecture review corrections applied  
**Duration:** Architecture design phase + architecture review  
**Deliverables:** 3 technical design documents + 1 architecture review document

---

### Architecture Review Summary

**7 Critical Issues Identified and Corrected:**

1. ✅ **Polling Strategy Reconciliation** — Confirmed 5-minute only, documented rate budget
2. ✅ **Database Design** — Added `customers` table, removed `opt_outs`, encrypted PII fields
3. ✅ **Messaging Architecture** — Added `MessagingProvider` abstraction (WebSocket/WhatsApp/Mock)
4. ✅ **State Machine Completeness** — Full transition matrix, validation rules, side effects
5. ✅ **PII Security** — Fernet encryption, PIIMasker, log sanitization, 90-day retention
6. ✅ **Performance Claims** — Changed to targets with assumptions, added measurement plans
7. ✅ **API Consistency** — Corrected to 11 REST + 1 WebSocket, 7 events, removed redundancy

**Review Document:** `docs/architecture-review.md` — Complete analysis of all issues with rationale

---

### What Was Delivered

**Architecture Documentation:**
1. **docs/architecture.md** — System architecture design (CORRECTED)
   - High-level component diagram
   - Module responsibilities and boundaries
   - **NEW:** MessagingProvider abstraction layer
   - Data flow diagrams (3 flows documented)
   - **CORRECTED:** Security with encryption, masking, retention
   - Scalability considerations

2. **docs/database-schema.md** — Complete database schema (CORRECTED)
   - **CORRECTED:** 9 tables (customers added, opt_outs removed)
   - SQLAlchemy models with encrypted PII
   - Entity relationship diagram
   - Indexes and constraints
   - Sample queries

3. **docs/api-contracts.md** — API specifications (CORRECTED)
   - **CORRECTED:** 11 REST + 1 WebSocket endpoints
   - 7 WebSocket events
   - Pydantic request/response schemas
   - Error handling

4. **docs/architecture-review.md** — Architecture review ✅ NEW
   - 7 issues with corrections
   - Detailed rationale
   - Implementation notes

---

### Key Corrections Applied

#### Database Changes
- **ADDED:** `customers` table (id, phone_encrypted, phone_hash, opted_out, preferred_language)
- **REMOVED:** `opt_outs` table (replaced by customers.opted_out boolean)
- **CHANGED:** `shipments.customer_id` FK to customers
- **CHANGED:** `conversations.pii_token_map` → `pii_token_map_encrypted` (Fernet encrypted)

#### Security Enhancements
- **ADDED:** Fernet encryption for all PII (`PIIEncryption` service)
- **ADDED:** `PIIMasker` service for LLM calls
- **ADDED:** `PIISafeFormatter` for logging
- **ADDED:** 90-day retention policy with automated cleanup job

#### Architecture Additions
- **ADDED:** `MessagingProvider` abstraction
- **ADDED:** Complete state machine transition matrix
- **ADDED:** Performance measurement plans
- **ADDED:** Load testing requirements

#### API Corrections
- **REMOVED:** `/api/conversations/:id/messages` (redundant)
- **CORRECTED:** Endpoint count documentation (11 REST + 1 WebSocket)

---

### Key Design Decisions

#### 1. Modular Monolith Architecture

**Layers:**
- **API Layer (Routers):** Route handlers, request validation
- **Service Layer:** Business logic, orchestration
- **Data Access Layer:** SQLAlchemy ORM models
- **Background Jobs:** Polling, reminders (APScheduler)

**Why not microservices?**
- Pilot scale doesn't warrant complexity of distributed systems
- Single database transaction guarantees (conversation state consistency)
- Easier to develop, test, and deploy
- Can split into microservices post-pilot if needed

---

#### 2. Database Design Highlights

**9 Tables:**
1. `shipments` — NDR shipment data from TMS
2. `conversations` — Conversation state and metadata
3. `messages` — All messages (AI, customer, operator)
4. `conversation_outcomes` — Final resolution data
5. `timeline_events` — Complete audit trail
6. `processed_ndrs` — Deduplication tracking
7. `opt_outs` — Customer opt-out registry
8. `idempotency_records` — TMS write deduplication
9. `brand_configs` — Brand-specific policies (future)

**Key Features:**
- UUID primary keys (avoid sequential guessing)
- JSONB columns for flexible data (`items`, `event_data`, `parameters`)
- Explicit indexes on query-heavy columns
- Foreign keys with CASCADE delete
- Timestamps on all tables

**Performance Optimizations:**
- Composite indexes: `(status, updated_at)`, `(awb, created_at)`
- Covering indexes for dashboard queries
- Partitioning plan for `messages` table (future)

---

#### 3. API Design Principles

**REST Endpoints:**
- Resource-based URLs (`/api/conversations/:id`)
- Standard HTTP methods (GET, POST, PUT, DELETE)
- Pagination for list endpoints
- Filtering via query parameters

**WebSocket Events:**
- Real-time bidirectional communication
- Event-based messaging (`ai_message`, `status_update`, etc.)
- Automatic reconnection support

**Evaluation Endpoints:**
- Special endpoints for automated testing
- Synchronous message processing
- Bypasses opt-out checks (test mode only)

---

#### 4. Security Architecture

**PII Masking:**
```
Before LLM: "My phone is 9876543210" 
After masking: "My phone is <PHONE_TOKEN_1>"
Token map stored in database, replaced before TMS write
```

**Authentication:**
- Operations Dashboard: Bearer token (API key in env var)
- Customer Chat: No auth (open access via AWB)
- Evaluation: Enabled only when `ENABLE_EVAL_ENDPOINTS=true`

**Rate Limiting:**
- TMS API: 30 req/min (global rate limiter)
- Customer API: 100 req/min per IP
- WebSocket: 20 messages/min per connection

**Input Validation:**
- Pydantic schemas for all endpoints
- SQL injection protection via ORM
- HTML/JS sanitization for customer messages

---

#### 5. Data Flow Architecture

**Flow 1: Webhook → Conversation Start**
```
TMS → Webhook Handler → NDR Processor → AI Orchestrator → Database
```

**Flow 2: Customer Message → AI Response**
```
WebSocket → Conversation Engine → AI Orchestrator → Validator → Database → WebSocket
```

**Flow 3: Confirmation → TMS Write**
```
Conversation Engine → TMS Client (rate limited) → TMS API → Database (outcome + timeline)
```

**Key Insight:** Separation between LLM calls (NLU/generation) and deterministic logic (validation, TMS writes)

---

#### 6. Scalability Design

**Current Capacity:**
- 2,000 NDRs/day
- ~1,400 active conversations/day
- 100 concurrent WebSocket connections
- 40 concurrent operations users

**Scaling Strategy (Future):**
- **Horizontal:** Multiple FastAPI instances behind load balancer
- **Database:** Read replicas for dashboard queries
- **Background Jobs:** Celery with Redis broker
- **WebSocket:** Redis Pub/Sub for broadcasting

**Bottleneck:** TMS API rate limit (30 req/min) is the hard constraint

---

### Component Responsibilities

**Service Layer:**

1. **ConversationEngine** — Manages state machine, coordinates AI responses
2. **AIOrchestrator** — LLM integration (language detection, intent, extraction, generation)
3. **TMSClient** — TMS API integration with rate limiting and idempotency
4. **NDRProcessor** — NDR event deduplication and conversation creation
5. **Validator** — Deterministic validation (dates, pincodes, slots)

**Background Jobs:**

1. **Polling Job** — Every 5 minutes, catches missed webhooks
2. **Reminder Checker** — Every 5 minutes, sends reminders and escalates

**Middleware:**

1. **RateLimiter** — Global TMS API rate limiting (30 req/min)

---

### Technology Stack Finalized

**Backend:**
- Python 3.11+
- FastAPI (async-native web framework)
- SQLAlchemy (ORM)
- Alembic (database migrations)
- PostgreSQL (database)
- httpx (async HTTP client for TMS API)
- APScheduler (background jobs)
- Pydantic (data validation)

**Frontend:**
- React + Vite
- JavaScript (JSX)
- Tailwind CSS
- Axios (HTTP client)
- WebSocket client (native or library)

**AI:**
- OpenAI GPT-4o (recommended)
- Provider-agnostic design (can swap to Anthropic Claude, etc.)

**Infrastructure:**
- Docker + Docker Compose
- PostgreSQL container
- Environment-based configuration

---

### Database Schema Highlights

**Conversation State Tracking:**
- `status` enum: ACTIVE, WAITING_FOR_REPLY, REMINDER_SENT, ESCALATED, RESOLVED, CLOSED, HUMAN_TAKEOVER
- `validation_attempts` counter (max 2 re-asks)
- `redirect_count` counter (max 2 off-topic redirects)

**Idempotency Protection:**
- `idempotency_records` table stores TMS write operations
- `idempotency_key` (UUID) used as primary key
- Check table before retry on network timeout

**Timeline Audit Trail:**
- Every significant event logged in `timeline_events` table
- Event types: ndr_received, conversation_started, customer_message, ai_response, tms_write, escalated, human_takeover, conversation_closed
- Complete audit trail for compliance and debugging

**Opt-Out Enforcement:**
- `opt_outs` table with `phone` as primary key
- Check before starting any new conversation
- Permanent opt-out (no time-based expiry)

---

### API Endpoints Summary

**Conversation Management (5 endpoints):**
- POST /api/conversations — Start conversation
- GET /api/conversations/:id — Get conversation details
- POST /api/conversations/:id/takeover — Human takeover
- POST /api/conversations/:id/release — Release takeover

**NDR Management (2 endpoints):**
- GET /api/ndr — List NDRs with filters
- GET /api/ndr/:awb — Get NDR details

**Dashboard (2 endpoints):**
- GET /api/dashboard/metrics — KPIs
- GET /api/dashboard/timeline/:awb — Shipment timeline

**Webhooks (1 endpoint):**
- POST /webhooks/ndr — TMS webhook handler

**Evaluation (2 endpoints):**
- POST /api/eval/conversations — Start eval conversation
- POST /api/eval/conversations/:id/messages — Send eval message

**WebSocket (1 connection):**
- WS /ws/chat/:conversation_id — Real-time chat

---

### WebSocket Events

**Client → Server:**
- `customer_message` — Send message
- `typing` — Typing indicator

**Server → Client:**
- `ai_message` — AI response
- `operator_message` — Human response
- `status_update` — Conversation status change
- `conversation_closed` — Conversation ended
- `error` — Error occurred

---

### Validation & Error Handling

**Pydantic Schemas:**
- All request/response models defined
- Automatic validation by FastAPI
- Type hints for IDE support

**Error Response Format:**
```json
{
  "detail": "Human-readable message",
  "code": "ERROR_CODE",
  "field": "field_name"
}
```

**HTTP Status Codes:**
- 200 OK, 400 Bad Request, 401 Unauthorized, 403 Forbidden, 404 Not Found, 409 Conflict, 429 Too Many Requests, 500 Internal Server Error

---

### Open Questions Resolved

**Q1: How to handle concurrent WebSocket connections?**
**A:** FastAPI native WebSocket support, one connection per conversation. Use connection manager to track active connections.

**Q2: How to ensure message ordering?**
**A:** Database `created_at` timestamp with index. Messages retrieved in chronological order.

**Q3: How to handle TMS rate limit across multiple API instances?**
**A:** For pilot: single instance. For production: Redis-based distributed rate limiter.

**Q4: How to reconcile uncertain TMS writes?**
**A:** Check `idempotency_records` table. If no record, poll `GET /v1/shipments/{awb}` to verify state before retry.

**Q5: How to implement human takeover without race conditions?**
**A:** Database-level unique constraint on `taken_over_by` + status check. First operator wins, others get 403 error.

---

### Documentation Generated

**FastAPI Auto-Documentation:**
- Swagger UI: `http://localhost:8000/docs` (interactive API testing)
- ReDoc: `http://localhost:8000/redoc` (clean documentation view)
- OpenAPI JSON: `http://localhost:8000/openapi.json` (machine-readable spec)

---

### Next Steps (Milestone 3)

**Backend Implementation:**
1. Set up FastAPI project structure
2. Implement SQLAlchemy models
3. Create Alembic migrations
4. Implement TMS client with rate limiter
5. Implement conversation engine
6. Implement AI orchestrator
7. Implement background jobs
8. Write unit tests

**Estimated Duration:** 2-3 days

---

## Milestone 3: Backend Setup & TMS Integration 🚧 IN PROGRESS

**Status:** Backend foundation complete, TMS integration next  
**Duration:** Started Dec 23, 2026  
**Goal:** Complete backend core with database models, PII encryption, and project structure

---

### What Was Delivered

**Backend Project Structure:**
1. **FastAPI application** - `backend/app/main.py` with lifecycle management
2. **Configuration** - Environment-based settings with validation
3. **Database layer** - SQLAlchemy async with 9 models
4. **PII utilities** - Encryption (Fernet) and masking (token replacement)
5. **API routers** - Placeholder endpoints for all routes
6. **Background jobs** - APScheduler setup for polling and reminders

**Complete File Structure:**
```
backend/
├── app/
│   ├── __init__.py              ✅ Application package
│   ├── main.py                  ✅ FastAPI entry point
│   ├── config.py                ✅ Settings management
│   ├── database.py              ✅ SQLAlchemy async setup
│   ├── models/                  ✅ 9 database models
│   │   ├── __init__.py
│   │   ├── customer.py          ✅ Customer with encrypted PII
│   │   ├── shipment.py          ✅ Shipment (1:N with NDR)
│   │   ├── ndr_event.py         ✅ NDR events
│   │   ├── conversation.py      ✅ Conversation state machine
│   │   ├── message.py           ✅ All messages
│   │   ├── conversation_outcome.py ✅ TMS write tracking
│   │   ├── timeline_event.py    ✅ Audit trail
│   │   ├── processed_ndr.py     ✅ Deduplication
│   │   └── idempotency_record.py ✅ TMS idempotency
│   ├── routers/                 ✅ API endpoints (placeholders)
│   │   ├── __init__.py
│   │   ├── conversations.py
│   │   ├── ndr.py
│   │   ├── webhooks.py
│   │   └── dashboard.py
│   ├── utils/                   ✅ Utilities
│   │   ├── __init__.py
│   │   ├── pii_encryption.py    ✅ Fernet encryption
│   │   ├── pii_masking.py       ✅ Token replacement
│   │   └── phone_lookup.py      ✅ HMAC-SHA256 lookup
│   └── jobs/                    ✅ Background jobs
│       ├── __init__.py
│       └── scheduler.py         ✅ APScheduler setup
├── alembic/                     📁 Created (migrations pending)
├── tests/                       📁 Created (tests pending)
├── requirements.txt             ✅ Python dependencies
├── .env.example                 ✅ Environment template
├── .gitignore                   ✅ Python gitignore
├── README.md                    ✅ Project documentation
└── QUICKSTART.md                ✅ 5-minute setup guide
```

---

### Key Design Decisions

#### 1. Database Models with PII Encryption

**All PII fields encrypted at rest using Fernet:**
- `customers.phone_encrypted`, `name_encrypted`
- `shipments.address_line1_encrypted`, `address_city_encrypted`
- `ndr_events.customer_name_encrypted`
- `conversations.pii_token_map_encrypted`
- `messages.text_encrypted`
- `conversation_outcomes.parameters_encrypted`
- `timeline_events.description_encrypted`

**Phone Lookup:** HMAC-SHA256 for deterministic customer lookup without storing plaintext

**Customer ID:** Random UUID (not derived from PII for privacy)

---

#### 2. PII Masking for LLM Calls

**Strategy:** Replace PII with tokens before sending to OpenAI

```python
from app.utils import pii_masker

# Before LLM
text = "My phone is 9876543210"
masked, token_map = pii_masker.mask_message(text)
# masked: "My phone is <PHONE_TOKEN_1>"

# After LLM response
original = pii_masker.unmask_message(masked, token_map)
```

**Prevents:** PII exposure to third-party LLM providers

---

#### 3. Async Everything

**SQLAlchemy Async ORM:**
- `AsyncSession` for all database operations
- `create_async_engine` for connection pooling
- Async FastAPI endpoints with `async def`

**Benefits:**
- Handles concurrent requests efficiently
- Non-blocking TMS API calls
- Scales to 100+ concurrent WebSocket connections

---

#### 4. Configuration Management

**Environment-based settings with Pydantic:**
- Type-safe configuration
- Validation on startup
- Production safety checks

**Safety Checks:**
- Prevents production deployment with weak secrets
- Disables evaluation endpoints in production
- Validates all required keys

---

### Database Schema Highlights

**9 Tables:**
1. **customers** - Random UUID + encrypted PII + HMAC phone lookup
2. **shipments** - 1:N with NDR events
3. **ndr_events** - Links to conversation (1:1)
4. **conversations** - State machine + PII token map
5. **messages** - All messages (AI, customer, operator)
6. **conversation_outcomes** - TMS write tracking (1:N per conversation)
7. **timeline_events** - Complete audit trail
8. **processed_ndrs** - Webhook/polling deduplication
9. **idempotency_records** - TMS write deduplication

**Key Features:**
- UUID primary keys (non-guessable)
- JSONB for flexible data
- Indexes on query-heavy columns
- Timezone-aware timestamps (UTC storage, IST display)
- Enum types for state machines

---

### Next Steps (Remaining in Milestone 3)

**Services Layer:**
1. **TMSClient** - HTTP client with rate limiter (30 req/min)
2. **NDRProcessor** - Webhook/polling deduplication and conversation creation
3. **ConversationEngine** - State machine management (Milestone 4)
4. **AIOrchestrator** - LLM integration (Milestone 4)

**Background Jobs:**
1. **Polling Job** - Poll TMS every 5 minutes for missed webhooks
2. **Reminder Job** - Check for conversations needing reminders/escalation

**Testing:**
1. Unit tests for PII encryption/masking
2. Unit tests for phone lookup
3. Integration tests for TMS client
4. Database model tests

**Database Migrations:**
1. Set up Alembic
2. Generate initial migration
3. Test migration up/down

---

### Development Status

✅ **Completed:**
- Project structure
- Database models (all 9 tables)
- PII encryption/masking utilities
- Configuration management
- API routers (placeholders)
- Background job scheduler
- Documentation (README + QUICKSTART)

🚧 **In Progress:**
- TMS client implementation
- NDR processor service
- Background jobs implementation

⏳ **Pending:**
- Alembic migrations
- Unit tests
- Integration tests

---

### Quick Start

**Setup (5 minutes):**

```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
copy .env.example .env  # Edit with your keys
uvicorn app.main:app --reload
```

**Access API:**
- Docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

See `backend/QUICKSTART.md` for detailed setup guide.

---

### Technical Decisions Made

1. **Async SQLAlchemy** - Better concurrency for FastAPI
2. **Fernet encryption** - Simple, authenticated encryption for PII
3. **HMAC-SHA256 lookup** - Deterministic customer lookup without storing plaintext
4. **Token replacement masking** - Reversible PII masking for LLM calls
5. **APScheduler** - Simple background job scheduler (can migrate to Celery later)
6. **Pydantic settings** - Type-safe configuration with validation
7. **UUID primary keys** - Non-guessable, secure identifiers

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
