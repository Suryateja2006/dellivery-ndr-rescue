# Next Steps - Implementation Roadmap

**Current Status:** Milestone 3 at 60% completion  
**Date:** December 23, 2026

---

## Immediate Next Steps (This Week)

### 1. Complete TMS Client Service (Priority: HIGH)

**File:** `backend/app/services/tms_client.py`

**Implementation:**

```python
class TMSClient:
    """
    TMS API client with rate limiting and idempotency.
    
    Features:
    - Rate limiter: 30 req/min
    - Exponential backoff on 429/500
    - Idempotency key handling
    - Async HTTP with httpx
    """
    
    async def get_ndr_events(page: int, per_page: int) -> dict
    async def get_shipment(awb: str) -> dict
    async def reattempt(awb: str, date: str, slot: str, idempotency_key: str) -> dict
    async def update_address(awb: str, address: dict, idempotency_key: str) -> dict
    async def convert_to_prepaid(awb: str, idempotency_key: str) -> dict
    async def confirm_rto(awb: str, idempotency_key: str) -> dict
    async def opt_out(awb: str, idempotency_key: str) -> dict
    async def validate_pincode(pincode: str) -> dict
```

**Testing:**
- Mock TMS API responses
- Test rate limiter (30 req/min enforcement)
- Test exponential backoff (429 errors)
- Test idempotency (duplicate keys)

**Estimated Time:** 4 hours

---

### 2. Implement NDR Processor Service (Priority: HIGH)

**File:** `backend/app/services/ndr_processor.py`

**Implementation:**

```python
async def process_ndr_event(ndr_data: dict, db: AsyncSession):
    """
    Process NDR event from webhook or polling.
    
    Steps:
    1. Check if already processed (deduplication)
    2. Create/update customer (phone lookup)
    3. Create shipment record
    4. Create NDR event
    5. Start conversation
    6. Insert timeline event
    """
    
    # Deduplication
    ndr_id = ndr_data["ndr_id"]
    if await is_ndr_processed(ndr_id, db):
        return {"status": "already_processed"}
    
    # Mark as processed (race-safe)
    await mark_ndr_processed(ndr_id, ndr_data["awb"], "webhook", db)
    
    # Create/update customer
    customer = await get_or_create_customer(ndr_data["phone"], db)
    
    # Create shipment
    shipment = await create_shipment(ndr_data, customer.id, db)
    
    # Create NDR event
    ndr_event = await create_ndr_event(ndr_data, shipment.awb, db)
    
    # Create conversation
    conversation = await create_conversation(ndr_event.ndr_id, shipment.awb, db)
    
    # Timeline event
    await create_timeline_event(
        awb=shipment.awb,
        event_type="ndr_received",
        description=f"NDR received: {ndr_data['reason_code']}",
        db=db
    )
    
    return {"status": "processed", "conversation_id": str(conversation.id)}
```

**Testing:**
- Test deduplication (duplicate NDR IDs)
- Test customer lookup (existing vs new)
- Test race conditions (concurrent webhook + polling)

**Estimated Time:** 3 hours

---

### 3. Implement Background Polling Job (Priority: MEDIUM)

**File:** `backend/app/jobs/polling.py`

**Implementation:**

```python
async def poll_ndr_events():
    """
    Poll TMS for NDR events every 5 minutes.
    
    Fallback for missed webhooks.
    """
    async with AsyncSessionLocal() as db:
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
                if not await is_ndr_processed(ndr["ndr_id"], db):
                    all_processed = False
                    await process_ndr_event(ndr, db)
            
            # Early termination if all processed
            if all_processed:
                logger.info(f"Polling stopped at page {page} - all NDRs processed")
                break
            
            page += 1
```

**Testing:**
- Test pagination (multiple pages)
- Test early termination
- Test rate limit budget

**Estimated Time:** 2 hours

---

### 4. Set Up Alembic Migrations (Priority: MEDIUM)

**Setup:**

```bash
cd backend
alembic init alembic
```

**Configure `alembic/env.py`:**

```python
from app.database import Base
from app.models import *  # Import all models

target_metadata = Base.metadata
```

**Generate migration:**

```bash
alembic revision --autogenerate -m "Initial schema"
alembic upgrade head
```

**Testing:**
- Test migration up (create tables)
- Test migration down (drop tables)
- Verify all tables created correctly

**Estimated Time:** 2 hours

---

### 5. Write Unit Tests (Priority: LOW)

**Test Files:**

```
tests/
├── __init__.py
├── conftest.py                 # pytest fixtures
├── test_pii_encryption.py      # Encryption/decryption
├── test_pii_masking.py         # Token replacement
├── test_phone_lookup.py        # HMAC hashing
├── test_tms_client.py          # TMS API mocking
├── test_ndr_processor.py       # NDR processing
└── test_models.py              # Database models
```

**Example test:**

```python
# tests/test_pii_encryption.py
import pytest
from app.utils import pii_encryption

def test_encrypt_decrypt():
    plaintext = "9876543210"
    encrypted = pii_encryption.encrypt(plaintext)
    
    assert encrypted != plaintext
    assert pii_encryption.decrypt(encrypted) == plaintext

def test_encrypt_empty_string():
    assert pii_encryption.encrypt("") == ""
    assert pii_encryption.decrypt("") == ""
```

**Run tests:**

```bash
pytest --cov=app --cov-report=html
```

**Estimated Time:** 4 hours

---

## Week 2 Goals (Milestone 4)

### Conversation Engine Implementation

**File:** `backend/app/services/conversation_engine.py`

**Features:**
- State machine management
- Message processing
- Validation attempt tracking
- Redirect count tracking
- Human takeover support

**State Machine:**

```
ACTIVE → WAITING_FOR_REPLY → REMINDER_SENT → ESCALATED
                ↓
            RESOLVED → CLOSED
                ↓
        HUMAN_TAKEOVER
```

---

### AI Orchestrator Implementation

**File:** `backend/app/integrations/llm_provider.py`

**Features:**
- Language detection
- Intent classification
- Entity extraction
- Response generation
- Provider-agnostic design (OpenAI, Anthropic, etc.)

**Functions:**

```python
async def detect_language(text: str) -> str
async def classify_intent(text: str, context: dict) -> str
async def extract_entities(text: str, intent: str) -> dict
async def generate_response(context: dict) -> str
```

---

## Week 3 Goals (Milestone 5)

### TMS Write-back Implementation

- Reattempt scheduling
- Address updates
- Prepaid conversion
- RTO confirmation
- Opt-out handling

### Timeline Events

- Complete audit trail
- Dashboard integration

---

## Week 4 Goals (Milestone 6 & 7)

### Frontend Development

**Customer Chat Interface:**
- React components
- WebSocket integration
- Message display
- Typing indicators

**Operations Dashboard:**
- Metrics display
- Conversation list
- Takeover interface
- Timeline viewer

---

## Success Metrics

**Milestone 3 Complete When:**
- [x] Backend structure created (100%)
- [x] Database models implemented (100%)
- [x] PII utilities functional (100%)
- [ ] TMS client operational (0%)
- [ ] NDR processor working (0%)
- [ ] Background jobs running (0%)
- [ ] Alembic migrations set up (0%)
- [ ] Unit tests passing (0%)

**Current Progress:** 60% (3/8 complete)

---

## Potential Blockers

1. **TMS API Access**
   - Need valid API key to test
   - Mitigation: Use mock responses

2. **Database Setup**
   - PostgreSQL must be installed
   - Mitigation: Document setup in QUICKSTART.md

3. **OpenAI API Costs**
   - Testing LLM integration costs money
   - Mitigation: Defer to Milestone 4, use minimal test prompts

---

## How to Get Started

**If you're continuing implementation:**

1. **Review completed work:**
   ```bash
   # Read database models
   backend/app/models/
   
   # Read utilities
   backend/app/utils/
   ```

2. **Pick next task:**
   - Start with TMS Client (highest priority)
   - Then NDR Processor
   - Then Background Jobs

3. **Follow patterns:**
   - Use async/await
   - Encrypt PII before storing
   - Mask PII before LLM calls
   - Never log PII

4. **Test your code:**
   ```bash
   pytest
   black app/
   flake8 app/
   ```

---

## Questions?

- Architecture: `docs/architecture.md`
- Database: `docs/database-schema.md`
- API: `docs/api-contracts.md`
- Quick Start: `backend/QUICKSTART.md`
- Status: `MILESTONE-3-STATUS.md`

---

**Last Updated:** December 23, 2026  
**Next Review:** After TMS client implementation
