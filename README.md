# Dellivery NDR Rescue Platform

**AI-powered Delivery Recovery System for Logistics Operations**

## Project Status: Milestone 1 Complete ✅

**Current Phase:** Discovery & Requirements Analysis  
**Next Phase:** System Architecture & Database Design (awaiting approval)

---

## What This Project Does

Dellivery handles deliveries for 2,000 D2C brands. Approximately 18% of Cash-on-Delivery orders fail on their first delivery attempt (NDR - Non-Delivery Report). Each failed delivery that becomes Return-to-Origin (RTO) costs brands ₹150-₹200.

This platform automates the NDR recovery process through:
- **AI-powered customer conversations** in English, Hindi, Hinglish, and Tamil
- **Automated TMS integration** to resolve delivery failures
- **Operations dashboard** for human oversight and takeover
- **Real-time metrics** tracking rescue rate and resolution time

**Business Goal:** Reduce RTO rate from 31% to below 24% within 4 weeks of pilot deployment.

---

## Milestone 1: Discovery Complete

### Documents Created

1. **[docs/discovery.md](docs/discovery.md)** — Business discovery document
   - Users, existing workflow, problems, success metrics
   - Scope definition and risk analysis
   
2. **[docs/dataset-analysis.md](docs/dataset-analysis.md)** — Dataset analysis
   - 2,000 NDR events analyzed
   - 300 sample conversations with gold outcomes
   - Language distribution and action classification
   
3. **[docs/conversation-flows.md](docs/conversation-flows.md)** — Conversation patterns
   - 8 conversation flow patterns identified
   - State machine design
   - Edge case handling rules
   
4. **[docs/requirements-clarification.md](docs/requirements-clarification.md)** — Open questions
   - 12 clarification questions with recommendations
   - Assumptions for proceeding
   - Cost estimates (₹3.6 per rescued shipment ✅ under ₹10 target)

### Key Findings

**Dataset Analysis (2,000 NDR events):**
- 37.9% CUSTOMER_NOT_REACHABLE (most common)
- 23.1% ADDRESS_ISSUE (requires validation)
- 13.5% FUTURE_DELIVERY_REQUESTED
- 13.3% CUSTOMER_REFUSED
- 12.3% COD_NOT_READY

**Conversation Patterns (300 samples):**
- 9 distinct action types (reattempt, address_update, prepaid, rto, no_reply, close_politely, redirect, no_promise, opt_out)
- 70% of customers use Indian languages (Hindi, Hinglish, Tamil)
- 7% no-reply rate requires reminder + escalation logic
- 4% invalid pincode scenarios require validation loops

**Critical Requirements Identified:**
1. **Multilingual NLU** — Robust language detection and response generation
2. **Deterministic Validation** — Backend validation for dates, pincodes, slots (not LLM-based)
3. **Idempotency** — Mandatory for TMS writes to prevent double-booking
4. **PII Masking** — Required before sending data to LLM API
5. **State Machine** — Explicit conversation states for predictability
6. **Edge Case Handling** — STOP requests, discounts, off-topic, abusive language

---

## Technology Stack (Planned)

### Frontend
- React + Vite
- JavaScript (JSX)
- Tailwind CSS
- Axios + Socket.IO Client

### Backend
- **Python 3.11+**
- **FastAPI**
- **SQLAlchemy ORM**
- **PostgreSQL**
- **WebSockets** (FastAPI native support)
- **httpx** (async HTTP client for TMS API calls)

### AI
- OpenAI GPT-4o (recommended)
- Provider-agnostic service layer
- Structured JSON outputs

### Infrastructure
- Docker + Docker Compose
- Environment-based configuration
- Local development + cloud deployment ready

**Key Benefits of FastAPI:**
- Async/await native support (excellent for TMS API calls, WebSocket connections)
- Automatic OpenAPI documentation
- Pydantic data validation (perfect for TMS request/response schemas)
- Fast performance (comparable to Node.js)
- Excellent type hints and IDE support
- Built-in WebSocket support (no need for Socket.IO server-side)

---

## Project Structure (Planned)

```
IndiaAiOpen/
├── docs/
│   ├── discovery.md                  ✅ Created
│   ├── dataset-analysis.md           ✅ Created
│   ├── conversation-flows.md         ✅ Created
│   ├── requirements-clarification.md ✅ Created
│   ├── tms-integration-strategy.md   ✅ Created
│   └── customer-reminder-strategy.md ✅ Created
├── backend/
│   ├── app/
│   │   ├── main.py                   # FastAPI app entry point
│   │   ├── config.py                 # Configuration management
│   │   ├── database.py               # SQLAlchemy setup
│   │   ├── models/                   # SQLAlchemy ORM models
│   │   ├── schemas/                  # Pydantic schemas (request/response)
│   │   ├── routers/                  # FastAPI route handlers
│   │   │   ├── conversations.py
│   │   │   ├── ndr.py
│   │   │   ├── webhooks.py
│   │   │   └── evaluation.py
│   │   ├── services/
│   │   │   ├── tms_client.py         # TMS API integration
│   │   │   ├── conversation_engine.py
│   │   │   └── ai_orchestrator.py
│   │   ├── integrations/
│   │   │   └── llm_provider.py
│   │   ├── agents/
│   │   │   └── ndr_agent.py
│   │   ├── middleware/
│   │   │   └── rate_limiter.py
│   │   ├── utils/
│   │   │   ├── pii_masking.py
│   │   │   └── validators.py
│   │   └── jobs/
│   │       ├── polling.py            # Background polling job
│   │       └── reminders.py          # Reminder checker job
│   ├── alembic/                      # Database migrations
│   ├── requirements.txt
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   │   ├── CustomerChat/
│   │   │   └── Dashboard/
│   │   ├── components/
│   │   └── services/
│   └── package.json
├── 1797841775583-dellivery_pack_v1.1/ (pilot dataset)
├── docker-compose.yml
└── README.md
```

---

## Development Milestones

- [x] **Milestone 1:** Discovery & Requirements Analysis ✅
- [x] **Milestone 2:** System Architecture & Database Design ✅
- [x] **Milestone 3:** Backend Setup & TMS Integration ✅ **COMPLETE**
- [ ] **Milestone 4:** Conversation Engine & AI Orchestration
- [ ] **Milestone 5:** TMS Write-back & Timeline
- [ ] **Milestone 6:** Customer Chat Interface
- [ ] **Milestone 7:** Operations Dashboard
- [ ] **Milestone 8:** Evaluation, Security & Deployment

---

## Success Metrics (4-week pilot)

**Primary KPIs:**
- RTO Rate: **< 24%** (down from 31%)
- Re-attempt Success: **> 70%**
- Resolution Time: **< 2 hours** (median)

**Operational Metrics:**
- Customer Reach: **100%** within 30 minutes (requires customer chat access — see open questions)
- Cost per Rescue: **< ₹10** (preliminary estimate: ₹3.1, unverified)
- Rescue Rate: Track rescued vs total NDRs

**Quality Metrics:**
- Zero unauthorized promises
- 100% STOP compliance
- Zero double-bookings
- 90%+ language detection accuracy

---

## TMS Integration

**Sandbox API:** https://d2fx6o52qv8n2b.cloudfront.net

**Key Endpoints:**
- `POST /v1/sandbox/tenants` — Create API key
- `GET /v1/ndr` — Poll NDR events (paginated)
- `GET /v1/shipments/{awb}` — Get shipment details
- `POST /v1/shipments/{awb}/reattempt` — Schedule re-delivery
- `POST /v1/shipments/{awb}/address` — Update address
- `POST /v1/shipments/{awb}/payment-mode` — Convert to prepaid
- `POST /v1/shipments/{awb}/rto` — Confirm return
- `POST /v1/shipments/{awb}/opt-out` — Register STOP request
- `GET /v1/pincodes/{pincode}` — Validate serviceability

**Constraints:**
- Rate limit: 30 requests/minute
- Requires Idempotency-Key for writes
- Returns 429 (rate limit) and 500 (transient errors)
- Webhook events can be dropped (polling recommended)

---

## Dataset (Pilot Pack v1.1)

Located in: `1797841775583-dellivery_pack_v1.1/`

**Files:**
- `ndr_events.jsonl` — 2,000 NDR events (seed data)
- `sample_conversations.jsonl` — 300 annotated conversations with gold outcomes
- `client_brief.md` — Business requirements
- `kickoff_transcript.md` — Operational constraints
- `README.md` — Dataset documentation

**Usage:**
- NDR events seed the TMS sandbox (each API key gets a unique copy)
- Sample conversations are for evaluation harness (measure accuracy against gold outcomes)
- Do NOT hardcode answers for specific conversation IDs

---

## Evaluation Requirements

**Mandatory Endpoints (for automated testing):**

1. `POST /api/eval/conversations`
   - Request: `{awb, tms_api_key}`
   - Response: `{conversation_id, messages}`
   - Retrieves NDR and starts conversation

2. `POST /api/eval/conversations/{id}/messages`
   - Request: `{text}`
   - Response: `{messages}`
   - Processes customer message and returns AI replies

**Evaluation Criteria:**
- Action classification accuracy (target: > 90%)
- Information extraction accuracy (dates, addresses, pincodes)
- Language detection accuracy
- Edge case compliance (STOP, no_promise, redirect)

---

## Key Risks & Mitigations

**High-Risk:**
1. **Idempotency Failures** → Use Idempotency-Key headers, reconciliation logic
2. **LLM Accuracy** → Deterministic validation layer, evaluation harness
3. **PII Exposure** → Token replacement masking, audit logs
4. **Compliance Violations** → Hard constraints in backend, no LLM-based authorization

**Medium-Risk:**
5. **TMS Reliability** → Polling primary, exponential backoff, circuit breaker
6. **Rate Limiting** → Request queuing, distributed rate limiter
7. **Language Detection** → Multilingual LLM, test across all 4 languages

**Operational:**
8. **Human Takeover Failures** → State lock mechanism, WebSocket updates
9. **Cost Overrun** → Token usage monitoring, optimized prompts

---

## Open Questions (12)

See [docs/requirements-clarification.md](docs/requirements-clarification.md) for details.

**Critical (need decisions):**
1. LLM provider choice (OpenAI GPT-4o recommended)
2. Customer chat access mechanism (manual AWB entry recommended for pilot)
3. PII masking strategy (token replacement recommended)

**Medium (can use defaults):**
4. Conversation timeout (2 hours recommended)
5. Reminder timing (1 hour recommended)
6. Human takeover UI (unified interface recommended)

**Low (post-pilot):**
7. Brand-specific policies (uniform for pilot)
8. Deployment environment (local + Docker)
9. Authentication (API key for pilot)

---

## Preliminary Cost Estimate (1 month pilot)

⚠️ **IMPORTANT:** Preliminary estimate based on untested assumptions. See [docs/requirements-clarification.md](docs/requirements-clarification.md) for detailed breakdown and limitations.

**LLM API (OpenAI GPT-4o):**
- Assumptions: 1,400 conversations/day, 4 LLM calls each, 500+200 tokens per call
- **Estimated cost:** ~$924/month

**Infrastructure:**
- AWS setup: $20-76/month (depending on configuration)

**Total:** ~$944-1,000/month (₹79,000-84,000)

**Preliminary cost per rescue:** ₹3.1 (69% under ₹10 target)

**Confidence:** Low — Must be validated in pilot with actual token usage tracking.

---

## Next Steps (Awaiting Your Approval)

**Please review:**
1. [docs/discovery.md](docs/discovery.md) — Business discovery (users, problems, metrics, scope, risks)
2. [docs/dataset-analysis.md](docs/dataset-analysis.md) — Analysis of 2,000 NDR events and 300 conversations
3. [docs/conversation-flows.md](docs/conversation-flows.md) — Conversation patterns and state machine
4. [docs/requirements-clarification.md](docs/requirements-clarification.md) — 12 open questions with recommendations
5. [docs/tms-integration-strategy.md](docs/tms-integration-strategy.md) — TMS polling strategy (rate limit analysis)
6. [docs/customer-reminder-strategy.md](docs/customer-reminder-strategy.md) — In-app reminder limitations

**Questions for you:**
1. Should I proceed with OpenAI GPT-4o, or do you prefer another LLM provider?
2. Any of the 12 questions in requirements-clarification.md need explicit decisions?
3. Should I prepare Docker Compose setup or focus on local development only?
4. Any concerns or changes to the discovery findings?

**Once approved, Milestone 2 will begin:**
- System architecture design
- Database schema (Prisma models)
- API contract specifications
- Conversation state machine implementation plan

---

## Learning Resources (For Your Reference)

**TMS API Documentation:** https://d2fx6o52qv8n2b.cloudfront.net/

**Key Concepts:**
- **NDR (Non-Delivery Report):** Failed delivery attempt that requires customer intervention
- **RTO (Return to Origin):** Shipment returned to seller after failed resolution
- **COD (Cash on Delivery):** Payment method where customer pays courier at delivery
- **Prepaid Conversion:** Switching COD order to online payment
- **Idempotency:** Ensuring duplicate requests don't cause duplicate side effects
- **State Machine:** Explicit conversation states for predictable behavior

---

## Repository Status

**Current Phase:** Milestone 3 COMPLETE ✅ - Ready for Milestone 4

**What's Complete:**
- ✅ Milestone 1: Discovery & Requirements Analysis
- ✅ Milestone 2: System Architecture & Database Design
- ✅ Milestone 3: Backend Setup & TMS Integration (100%)

**What's Working:**
- Backend server runs: `cd backend && uvicorn app.main:app --reload`
- API documentation: http://localhost:8000/docs
- Database models with PII encryption (9 tables)
- TMS client with rate limiting (30 req/min)
- NDR processor with deduplication
- Background polling job (every 5 minutes)
- Background reminder job (every 5 minutes)
- Unit tests (25 tests across 5 files)
- Alembic database migrations

**Next Steps:**
- Milestone 4: Conversation Engine & AI Orchestration
  - LLM integration (OpenAI GPT-4o)
  - Language detection
  - Intent classification
  - Response generation
  - State machine logic

See `MILESTONE-3-STATUS.md` for completion report.  
See `backend/README.md` for setup instructions.
