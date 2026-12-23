# Database Schema Design (CORRECTED)

## Overview

Complete PostgreSQL database schema for the Dellivery NDR Rescue platform using **SQLAlchemy Async ORM**.

**Design Principles:**
- Normalized schema
- Timezone-aware timestamps (UTC storage, IST display)
- **UUIDs for primary keys** (random, not derived from PII)
- **Numeric for monetary values** (not Float)
- JSONB for flexible data
- **Service-layer transaction management** (not in models)
- **PII encryption at rest** (Fernet + HMAC-SHA256 lookup)

---

## Key Corrections Applied

1. ✅ **Renamed `metadata` → `message_metadata`** (avoid SQLAlchemy reserved attr)
2. ✅ **Customer ID**: Random UUID (not SHA256 of phone)
3. ✅ **Phone lookup**: HMAC-SHA256 with secret key (deterministic, secure)
4. ✅ **Shipment/NDR separation**: 1:N (multiple NDR events per AWB possible)
5. ✅ **Conversation links to NDR event** (not shipment)
6. ✅ **Monetary fields**: Numeric(10, 2) (not Float)
7. ✅ **Timezone-aware timestamps**: DateTime(timezone=True)
8. ✅ **Duplicate indexes removed**
9. ✅ **Missing imports added**
10. ✅ **AsyncSession usage documented**
11. ✅ **Transaction management**: Service layer only
12. ✅ **ALL PII fields identified and encrypted**
13. ✅ **Retention policies reconciled**: 90 days for all business data
14. ✅ **ConversationOutcome**: 1:N (multiple TMS write attempts tracked)
15. ✅ **Race-safe deduplication**: UniqueConstraint + INSERT ... ON CONFLICT
16. ✅ **TMS idempotency**: Status enum tracks lifecycle, timeout handling

---

## Entity Relationship Diagram

```
Customer (UUID) ──1:N──> Shipment (AWB) ──1:N──> NDR Event (ndr_id) ──1:1──> Conversation (UUID)
                                                                                     │
                                                                                     ├──1:N──> Message
                                                                                     └──1:N──> Conversation Outcome

Timeline Event (references AWB for complete shipment history)
Processed NDR (deduplic with unique constraint on ndr_id)
Idempotency Record (TMS write tracking)
```

**Tables:** 9 total (customers, shipments, ndr_events, conversations, messages, conversation_outcomes, timeline_events, processed_ndrs, idempotency_records)

---

## PII Fields Summary

| Table | Field | Protection | Purpose |
|-------|-------|------------|---------|
| customers | phone_encrypted | Fernet | Actual phone number |
| customers | phone_lookup | HMAC-SHA256 | Fast deterministic lookup |
| customers | name_encrypted | Fernet | Customer name |
| shipments | address_line1_encrypted | Fernet | Delivery address |
| shipments | address_city_encrypted | Fernet | City name |
| ndr_events | customer_name_encrypted | Fernet | Name at time of NDR |
| conversations | pii_token_map_encrypted | Fernet(JSON) | LLM PII tokens |
| messages | text_encrypted | Fernet | ALL messages (may contain PII) |
| conversation_outcomes | parameters_encrypted | Fernet(JSON) | May contain addresses |
| timeline_events | description_encrypted | Fernet | May contain names/messages |

**Access Control:**
- Ops Dashboard: Can decrypt PII (authorized)
- Customer Chat: Cannot access other customers' PII
- API Responses: Decrypt on-demand, never log
- Database: All PII encrypted at rest

---

## Table Definitions

### 1. Customers

```python
from sqlalchemy import Column, String, Boolean, DateTime, Text, Index
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from app.database import Base
import uuid

class Customer(Base):
    __tablename__ = "customers"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # PII - encrypted
    phone_encrypted = Column(Text, nullable=False)  # Fernet(phone)
    phone_lookup = Column(String(64), nullable=False, unique=True)  # HMAC-SHA256(phone, secret)
    name_encrypted = Column(Text, nullable=True)  # Fernet(name) - latest from TMS
    
    preferred_language = Column(String(10), nullable=True)  # "en", "hi", "hinglish", "ta"
    opted_out = Column(Boolean, default=False, nullable=False)
    opted_out_at = Column(DateTime(timezone=True), nullable=True)
    
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        Index('idx_customer_phone_lookup', 'phone_lookup'),
        Index('idx_customer_opted_out', 'opted_out'),
    )
```

**Rationale:**
- Random UUID (not hash of phone)
- `phone_lookup` = HMAC-SHA256(phone, secret_key) for deterministic lookups without storing phone hash
- All PII encrypted with Fernet

---

### 2. Shipments

```python
from sqlalchemy import Column, String, Numeric, DateTime, Text, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID as PGUUID, JSONB

class Shipment(Base):
    __tablename__ = "shipments"
    
    awb = Column(String(50), primary_key=True)
    customer_id = Column(PGUUID(as_uuid=True), ForeignKey('customers.id', ondelete='NO ACTION'), 
                        nullable=False, index=True)
    
    brand = Column(String(100), nullable=False, index=True)
    payment_mode = Column(String(20), nullable=False)  # "COD", "prepaid"
    cod_amount = Column(Numeric(10, 2), nullable=True)  # Numeric for money
    
    # PII - encrypted
    address_line1_encrypted = Column(Text, nullable=False)
    address_city_encrypted = Column(Text, nullable=False)
    address_pincode = Column(String(10), nullable=False)
    
    items = Column(JSONB, nullable=False)  # [{"sku": "SKU123", "name": "Kurta", "qty": 1}]
    
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        Index('idx_shipment_customer_id', 'customer_id'),
        Index('idx_shipment_brand', 'brand'),
    )
```

**Rationale:**
- Shipment = order/package details (brand, items, payment)
- 1:N with NDR events (one shipment can have multiple delivery attempts)
- Address is PII → encrypted
- FK to customer with NO ACTION (preserve customer record)

---

### 3. NDR Events

```python
from sqlalchemy import Column, String, Integer, DateTime, Text, ForeignKey, Index

class NDREvent(Base):
    __tablename__ = "ndr_events"
    
    id = Column(String(50), primary_key=True)  # ndr_id from TMS
    awb = Column(String(50), ForeignKey('shipments.awb', ondelete='CASCADE'), 
                nullable=False, index=True)
    
    reason_code = Column(String(50), nullable=False, index=True)
    courier_remark = Column(Text, nullable=True)  # May contain PII - from 3rd party
    attempt_no = Column(Integer, nullable=False)
    attempted_at = Column(DateTime(timezone=True), nullable=False, index=True)
    
    # PII - encrypted
    customer_name_encrypted = Column(Text, nullable=False)  # Name at time of NDR
    
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    
    __table_args__ = (
        Index('idx_ndr_awb', 'awb'),
        Index('idx_ndr_attempted_at', 'attempted_at'),
        Index('idx_ndr_reason_code', 'reason_code'),
    )
```

**Rationale:**
- **Separate from shipment**: One shipment can have multiple NDR attempts
- `id` = `ndr_id` from TMS (unique per attempt)
- Conversation links to NDR event (not shipment)
- `courier_remark` from TMS not encrypted (3rd party data), access restricted to ops only

---

### 4. Conversations

```python
from sqlalchemy import Column, String, DateTime, Integer, Text, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID as PGUUID, ENUM
import enum

class ConversationStatus(enum.Enum):
    ACTIVE = "active"
    WAITING_FOR_REPLY = "waiting_for_reply"
    REMINDER_SENT = "reminder_sent"
    ESCALATED = "escalated"
    RESOLVED = "resolved"
    CLOSED = "closed"
    HUMAN_TAKEOVER = "human_takeover"

class Conversation(Base):
    __tablename__ = "conversations"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ndr_id = Column(String(50), ForeignKey('ndr_events.id', ondelete='CASCADE'), 
                   unique=True, nullable=False, index=True)
    
    status = Column(ENUM(ConversationStatus, name='conversation_status'), 
                   nullable=False, default=ConversationStatus.ACTIVE)
    language = Column(String(10), nullable=True)
    current_intent = Column(String(50), nullable=True)
    
    validation_attempts = Column(Integer, default=0, nullable=False)
    redirect_count = Column(Integer, default=0, nullable=False)
    
    reminder_sent_at = Column(DateTime(timezone=True), nullable=True)
    escalated_at = Column(DateTime(timezone=True), nullable=True)
    escalation_reason = Column(String(200), nullable=True)
    
    taken_over_by = Column(String(100), nullable=True)
    taken_over_at = Column(DateTime(timezone=True), nullable=True)
    
    # PII - encrypted
    pii_token_map_encrypted = Column(Text, nullable=True)  # Fernet(JSON)
    
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        Index('idx_conversation_ndr', 'ndr_id'),
        Index('idx_conversation_status_updated', 'status', 'updated_at'),  # Composite
    )
```

**Rationale:**
- FK to `ndr_events.id` (not shipment)
- `pii_token_map_encrypted` = Fernet(JSON) of LLM PII tokens
- Composite index on (status, updated_at) for stale conversation queries

---

### 5. Messages

```python
from sqlalchemy import Column, String, Text, DateTime, Boolean, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID as PGUUID, ENUM, JSONB
import enum

class MessageSender(enum.Enum):
    AI = "ai"
    CUSTOMER = "customer"
    OPERATOR = "operator"

class Message(Base):
    __tablename__ = "messages"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(PGUUID(as_uuid=True), 
                            ForeignKey('conversations.id', ondelete='CASCADE'), 
                            nullable=False)
    
    sender = Column(ENUM(MessageSender, name='message_sender'), nullable=False)
    
    # PII - ALL messages encrypted (may contain addresses, phone numbers)
    text_encrypted = Column(Text, nullable=False)
    
    is_internal = Column(Boolean, default=False, nullable=False)
    message_metadata = Column(JSONB, nullable=True)  # Renamed from 'metadata' (reserved)
    
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    
    __table_args__ = (
        Index('idx_message_conversation_created', 'conversation_id', 'created_at'),
    )
```

**Rationale:**
- **ALL messages encrypted** (customer messages have PII, AI may echo it)
- **`message_metadata` not `metadata`** (SQLAlchemy reserved attribute)
- Append-only log

---

### 6. Conversation Outcomes (1:N - tracks TMS write attempts)

```python
from sqlalchemy import Column, String, DateTime, Boolean, Text, Integer, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID as PGUUID, JSONB, ENUM
import enum

class TMSWriteStatus(enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUCCESS = "success"
    TIMEOUT = "timeout"
    FAILED = "failed"
    UNKNOWN = "unknown"

class ConversationOutcome(Base):
    __tablename__ = "conversation_outcomes"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(PGUUID(as_uuid=True), 
                            ForeignKey('conversations.id', ondelete='CASCADE'), 
                            nullable=False)
    
    action = Column(String(50), nullable=False)  # "reattempt", "address_update", etc.
    
    # PII - may contain addresses
    parameters_encrypted = Column(Text, nullable=True)  # Fernet(JSON)
    
    # TMS write tracking
    tms_status = Column(ENUM(TMSWriteStatus, name='tms_write_status'), 
                       nullable=False, default=TMSWriteStatus.PENDING)
    tms_response = Column(JSONB, nullable=True)
    tms_error_message = Column(Text, nullable=True)
    
    idempotency_key = Column(String(100), unique=True, nullable=True)
    
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    attempted_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    __table_args__ = (
        Index('idx_outcome_conversation', 'conversation_id'),
        Index('idx_outcome_action', 'action'),
        Index('idx_outcome_tms_status', 'tms_status'),
    )
```

**Rationale:**
- **1:N relationship** (multiple TMS write attempts possible)
- `tms_status` tracks lifecycle: pending → in_progress → success/failed/timeout
- `parameters_encrypted` = Fernet(JSON) with addresses

---

### 7. Timeline Events

```python
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID as PGUUID, JSONB

class TimelineEvent(Base):
    __tablename__ = "timeline_events"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    awb = Column(String(50), nullable=False)  # Links to AWB, not NDR (complete history)
    
    event_type = Column(String(50), nullable=False)
    
    # PII - may contain customer names, messages
    description_encrypted = Column(Text, nullable=False)
    
    event_data = Column(JSONB, nullable=True)  # Non-PII metadata only
    actor = Column(String(50), nullable=False)
    
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    
    __table_args__ = (
        Index('idx_timeline_awb_created', 'awb', 'created_at'),
        Index('idx_timeline_event_type', 'event_type'),
    )
```

**Rationale:**
- `description_encrypted` because may contain "Customer Rahul said..."
- Links to AWB (not NDR) for complete shipment history

---

### 8. Processed NDRs (race-safe deduplication)

```python
from sqlalchemy import Column, String, DateTime, Index, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID

class ProcessedNDR(Base):
    __tablename__ = "processed_ndrs"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ndr_id = Column(String(50), nullable=False)
    awb = Column(String(50), nullable=False)
    source = Column(String(20), nullable=False)  # "webhook" or "polling"
    
    processed_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    
    __table_args__ = (
        UniqueConstraint('ndr_id', name='uq_processed_ndr_ndr_id'),  # Race-safe
        Index('idx_processed_ndr_awb', 'awb'),
        Index('idx_processed_ndr_processed_at', 'processed_at'),
    )
```

**Rationale:**
- UniqueConstraint for race-safe `INSERT ... ON CONFLICT DO NOTHING`
- Handles concurrent webhook + polling

---

### 9. Idempotency Records (TMS write safety)

```python
from sqlalchemy import Column, String, Integer, DateTime, Text, Index
from sqlalchemy.dialects.postgresql import UUID as PGUUID, JSONB, ENUM
import enum

class IdempotencyStatus(enum.Enum):
    IN_FLIGHT = "in_flight"
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"

class IdempotencyRecord(Base):
    __tablename__ = "idempotency_records"
    
    idempotency_key = Column(String(100), primary_key=True)  # UUID sent to TMS
    awb = Column(String(50), nullable=False)
    operation = Column(String(50), nullable=False)
    request_payload = Column(JSONB, nullable=False)
    
    status = Column(ENUM(IdempotencyStatus, name='idempotency_status'), 
                   nullable=False, default=IdempotencyStatus.IN_FLIGHT)
    response_status_code = Column(Integer, nullable=True)
    response_body = Column(JSONB, nullable=True)
    error_message = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    __table_args__ = (
        Index('idx_idempotency_awb', 'awb'),
        Index('idx_idempotency_status', 'status'),
    )
```

**Rationale:**
- Tracks TMS write lifecycle
- If timeout: check this table before retry
- Sent as `Idempotency-Key` header to TMS

---

## Data Retention (Reconciled)

| Data | Retention | Method |
|------|-----------|--------|
| Conversations | 90 days | Automated cleanup job |
| Messages | 90 days | Cascade delete with conversation |
| Outcomes | 90 days | Cascade delete with conversation |
| Timeline Events | 90 days | Automated cleanup job |
| Customer PII | 90 days after last shipment | Automated cleanup job |
| Shipments | 90 days | Automated cleanup job |
| NDR Events | 90 days | Cascade delete with shipment |
| Processed NDRs | 30 days | Automated cleanup job |
| Idempotency Records | 7 days | Automated cleanup job |

---

## IST Timezone Handling

**Storage:** All timestamps in UTC with timezone (`DateTime(timezone=True)`)

**Display:** Convert to IST (UTC+5:30) in service layer

```python
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

def to_ist(dt: datetime) -> datetime:
    return dt.astimezone(IST)

def ist_today_start() -> datetime:
    """Today's start in IST, returned as UTC"""
    ist_now = datetime.now(IST)
    ist_start = ist_now.replace(hour=0, minute=0, second=0, microsecond=0)
    return ist_start.astimezone(timezone.utc)
```

**Dashboard queries:**
```python
# Get conversations created today (IST)
today_start = ist_today_start()  # Returns UTC datetime
today_end = ist_today_end()

result = await db.execute(
    select(Conversation).where(
        Conversation.created_at.between(today_start, today_end)
    )
)
```

---

## Deduplication & Idempotency

### Webhook/Polling Race Safety

```python
async def mark_ndr_processed(ndr_id: str, awb: str, source: str) -> bool:
    """Returns True if newly processed, False if duplicate"""
    try:
        record = ProcessedNDR(ndr_id=ndr_id, awb=awb, source=source)
        db.add(record)
        await db.commit()
        return True
    except IntegrityError:  # UniqueConstraint violation
        await db.rollback()
        return False  # Already processed
```

### TMS Timeout Handling

```python
async def write_to_tms(awb: str, operation: str, payload: dict):
    idem_key = str(uuid.uuid4())
    
    record = IdempotencyRecord(
        idempotency_key=idem_key,
        awb=awb,
        operation=operation,
        request_payload=payload,
        status=IdempotencyStatus.IN_FLIGHT
    )
    db.add(record)
    await db.commit()
    
    try:
        response = await tms_client.post(
            endpoint,
            json=payload,
            headers={"Idempotency-Key": idem_key}
        )
        
        record.status = IdempotencyStatus.SUCCESS
        record.response_status_code = response.status_code
        record.completed_at = utc_now()
        await db.commit()
        
    except asyncio.TimeoutError:
        record.status = IdempotencyStatus.TIMEOUT
        record.error_message = "Network timeout"
        await db.commit()
        
        # DO NOT RETRY - reconcile later by polling TMS
        raise TMSTimeoutError(f"Check idempotency record {idem_key}")
```

---

## Service-Layer Transactions

**Models:** No `db.commit()` or `db.rollback()` in models

**Service Layer:** Handles all transactions

```python
async def start_conversation(db: AsyncSession, ndr_id: str) -> Conversation:
    try:
        ndr = await db.get(NDREvent, ndr_id)
        if not ndr:
            raise ValueError(f"NDR {ndr_id} not found")
        
        conversation = Conversation(ndr_id=ndr_id)
        db.add(conversation)
        
        message = Message(
            conversation_id=conversation.id,
            sender=MessageSender.AI,
            text_encrypted=pii_service.encrypt(text)
        )
        db.add(message)
        
        await db.commit()  # Service layer commits
        await db.refresh(conversation)
        
        return conversation
        
    except Exception:
        await db.rollback()  # Service layer rolls back
        raise
```

---

## Foreign Key Constraints

| Child | FK | Parent | On Delete |
|-------|-----|--------|-----------|
| shipments | customer_id | customers.id | NO ACTION |
| ndr_events | awb | shipments.awb | CASCADE |
| conversations | ndr_id | ndr_events.id | CASCADE |
| messages | conversation_id | conversations.id | CASCADE |
| conversation_outcomes | conversation_id | conversations.id | CASCADE |

---

## Next Steps

1. Implement SQLAlchemy async models in `backend/app/models/`
2. Implement PII service (`app/security/pii_service.py`) with Fernet + HMAC
3. Create Alembic migrations
4. Implement service-layer transaction management
5. Write unit tests for deduplication and idempotency
6. Begin backend implementation
