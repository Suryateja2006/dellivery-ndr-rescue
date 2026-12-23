# Schema & API Corrections - Summary

## Overview

Completed comprehensive technical review and corrections of database schema and API contracts based on FDE assignment requirements.

**Status:** ✅ Complete - Ready for implementation

**Files Updated:**
- `docs/database-schema.md` (replaced with corrected version)
- `docs/api-contracts.md` (replaced with corrected version)
- `docs/SCHEMA-API-REVIEW-DECISIONS.md` (new - decision log)

**Old Versions Preserved:**
- `docs/database-schema-OLD.md`
- `docs/api-contracts-OLD.md`

---

## Database Corrections Applied (17 total)

### Critical Fixes

1. ✅ **Renamed `metadata` → `message_metadata`** (avoid SQLAlchemy reserved attribute)
2. ✅ **Customer ID**: Random UUID (not SHA256 of phone)
3. ✅ **Phone lookup**: HMAC-SHA256 with secret key (deterministic, secure)
4. ✅ **Shipment/NDR separation**: 1:N relationship (multiple NDR attempts per AWB)
5. ✅ **Conversation links to NDR event** (not shipment directly)
6. ✅ **Monetary fields**: `Numeric(10, 2)` (not Float for precision)
7. ✅ **Timezone-aware timestamps**: `DateTime(timezone=True)` - UTC storage, IST display
8. ✅ **Duplicate indexes removed**: Only one index per column/composite
9. ✅ **Missing imports added**: UUID, JSONB, ENUM, func from SQLAlchemy
10. ✅ **AsyncSession usage**: All models designed for async operations
11. ✅ **Transaction management**: Moved from models to service layer
12. ✅ **ALL PII fields identified and encrypted**:
    - customers: `phone_encrypted`, `phone_lookup`, `name_encrypted`
    - shipments: `address_line1_encrypted`, `address_city_encrypted`
    - ndr_events: `customer_name_encrypted`
    - conversations: `pii_token_map_encrypted`
    - messages: `text_encrypted` (ALL messages)
    - conversation_outcomes: `parameters_encrypted`
    - timeline_events: `description_encrypted`
13. ✅ **Retention policies reconciled**: 90 days for all business data
14. ✅ **ConversationOutcome**: 1:N (multiple TMS write attempts tracked)
15. ✅ **Race-safe deduplication**: `UniqueConstraint('ndr_id')` + `INSERT ... ON CONFLICT`
16. ✅ **TMS idempotency**: Status enum tracks lifecycle (pending → in_progress → success/failed/timeout)
17. ✅ **Timeout handling defined**: Do NOT retry on timeout - reconcile later

---

## API Corrections Applied (11 total)

### Authentication & Authorization

1. ✅ **Customer authentication labeled as demo-only**: Unauthenticated AWB access for pilot, production requires phone OTP
2. ✅ **Conversation retrieval authorization defined**: UUID-based access control for pilot, phone verification for production
3. ✅ **WebSocket authorization defined**: No auth check in pilot (UUID secrecy), JWT verification for production
4. ✅ **Webhook authentication documented**: No signature verification in pilot (IP whitelist), HMAC for production

### TMS Integration

5. ✅ **Evaluation endpoints - TMS credentials removed**: Use server-side credentials only (not caller-supplied)
6. ✅ **TMS timeout behavior defined**: Mark as TIMEOUT status, do not retry, reconcile later
7. ✅ **Unknown TMS outcomes handled**: Mark as UNKNOWN status, reconcile by polling shipment state

### Dashboard & Metrics

8. ✅ **Dashboard metric aggregation corrected**: Use IST date boundaries (`ist_today_start()`, `ist_today_end()`)
9. ✅ **Rescue count definition**: Outcomes with `tms_status=SUCCESS` and `action` in `['reattempt', 'address_update', 'prepaid']`

### PII & Security

10. ✅ **PII exposure in API responses reviewed**:
    - Ops Dashboard: Decrypt PII (authorized)
    - Customer Chat: Only customer's own PII
    - Logs: Never log plaintext PII
11. ✅ **Endpoint inventory verified**: 11 REST + 1 WebSocket + 7 events (consistent across docs)

---

## Key Design Decisions

### 1. Shipment vs NDR Event Separation

**Problem:** Original schema had `shipments` table with `ndr_id` (1:1 relationship)

**Dataset Finding:** Current dataset shows 1:1 (one NDR per AWB)

**TMS Spec:** `attempt_no` field suggests multiple attempts possible

**Decision:** Separate `shipments` and `ndr_events` tables (1:N)

**Rationale:** 
- If TMS sends multiple NDR events for same AWB (retry attempts), schema supports it
- Conversation links to specific NDR event (not shipment)
- Conservative design - handles future TMS behavior

**Impact:** More tables (9 instead of 8), but normalized and future-proof

---

### 2. Customer ID: Random UUID vs Phone Hash

**Problem:** Original used SHA256(phone) as customer ID

**Security Issue:** Phone numbers have limited entropy (~10 billion combinations), SHA256 not suitable for hashing low-entropy data

**Decision:** Random UUID for customer ID, HMAC-SHA256(phone, secret) for lookup

**Rationale:**
- UUID prevents correlation attacks
- HMAC with secret key provides secure deterministic lookup
- Phone never stored unhashed (only encrypted)

**Implementation:**
```python
customer_id = uuid.uuid4()  # Random
phone_lookup = hmac.new(secret_key, phone.encode(), 'sha256').hexdigest()  # For lookups
phone_encrypted = fernet.encrypt(phone.encode())  # For storage
```

---

### 3. ConversationOutcome: 1:1 vs 1:N

**Problem:** Original schema had unique constraint on `conversation_id` (1:1 relationship)

**TMS Reality:** Network timeouts, retries, failures mean multiple TMS write attempts possible

**Decision:** Remove unique constraint, allow 1:N (multiple outcomes per conversation)

**Rationale:**
- Track all TMS write attempts (audit trail)
- Handle retries after failures
- Reconcile timeouts with multiple status records

**Latest Outcome:** Service layer queries `ORDER BY created_at DESC LIMIT 1` to get most recent

---

### 4. Pilot Security vs Production Security

**Pilot (Acceptable for 5-day FDE assignment):**
- ⚠️ No customer authentication (anyone with AWB can access)
- ⚠️ No webhook signature verification (IP whitelist only)
- ⚠️ No WebSocket auth (UUID-based access control)
- ⚠️ Evaluation endpoints enabled (testing only)

**Production (Required before launch):**
- ✅ Customer phone verification (SMS OTP)
- ✅ Webhook HMAC signature verification
- ✅ WebSocket JWT authentication
- ✅ Evaluation endpoints disabled

**Documentation:** All security gaps explicitly labeled as "demo-only" with production requirements

---

### 5. PII Encryption: Fernet vs AES-GCM

**Decision:** Fernet (symmetric encryption from `cryptography` library)

**Rationale:**
- Simple API (`encrypt()/decrypt()`)
- Authenticated encryption (prevents tampering)
- Timestamp included (can expire tokens if needed)
- Python standard for Fernet

**Key Management:**
- Pilot: Single key in environment variable `PII_ENCRYPTION_KEY`
- Production: Consider key rotation strategy (re-encrypt all records)

---

### 6. Timezone Handling: UTC vs IST

**Problem:** Timestamps stored as naive datetime (no timezone)

**Decision:** Store UTC with timezone (`DateTime(timezone=True)`), display IST

**Rationale:**
- UTC storage is industry standard (no DST issues)
- IST conversion in service layer (not database)
- Dashboard queries use IST date boundaries

**Implementation:**
```python
# Service layer
def ist_today_start() -> datetime:
    ist_now = datetime.now(ZoneInfo("Asia/Kolkata"))
    ist_start = ist_now.replace(hour=0, minute=0, second=0)
    return ist_start.astimezone(timezone.utc)  # Return as UTC for DB query
```

---

### 7. TMS Timeout Handling: Retry vs Reconcile

**Problem:** Network timeout during TMS write (unknown if TMS received request)

**Dangerous Approach:** Retry immediately (could cause duplicate TMS operations)

**Decision:** Do NOT retry, reconcile later by polling TMS

**Flow:**
1. TMS write times out
2. Mark idempotency record as `TIMEOUT` status
3. Show "Processing, please wait" to customer
4. Background job polls TMS shipment status (every 15 min)
5. Update outcome status based on TMS state (SUCCESS/FAILED)

**Rationale:** Safety over speed - prevent double-scheduling deliveries

---

## Unresolved Assumptions (10 total)

**See `docs/SCHEMA-API-REVIEW-DECISIONS.md` for full list**

**Pilot-Blocking:** None

**Production-Blocking:**
1. Customer phone verification (SMS provider selection)
2. PII encryption key rotation strategy
3. TMS webhook signature verification (ask TMS team)
4. Customer opt-out scope (permanent vs time-limited)
5. Evaluation endpoints deployment (must be disabled in production)

**All have acceptable defaults for 5-day pilot**

---

## Implementation Checklist

### Database (Milestone 3)

- [ ] Implement SQLAlchemy async models (`app/models/*.py`)
- [ ] Implement PII service (`app/security/pii_service.py`)
  - [ ] Fernet encryption/decryption
  - [ ] HMAC-SHA256 phone lookup
  - [ ] Encrypt/decrypt helpers
- [ ] Create Alembic migrations
  - [ ] All tables with timezone-aware timestamps
  - [ ] ENUM types for status fields
  - [ ] UniqueConstraint for race-safe inserts
- [ ] Write unit tests
  - [ ] Deduplication (concurrent webhook + polling)
  - [ ] Idempotency (timeout handling)
  - [ ] PII encryption round-trip

### API (Milestone 3)

- [ ] Implement FastAPI routers (`app/routers/*.py`)
- [ ] Add Pydantic schemas for request/response validation
- [ ] Add ops authentication middleware (Bearer token check)
- [ ] Implement WebSocket handler (`app/routers/websocket.py`)
- [ ] Add PII decryption in service layer (not routers)
- [ ] Add IST timezone conversion utilities
- [ ] Add error handling for TMS timeouts
- [ ] Write integration tests
  - [ ] All 11 REST endpoints
  - [ ] WebSocket events
  - [ ] Timeout/unknown TMS outcomes

### Documentation

- [ ] Update README with new schema
- [ ] Document PII encryption key generation
- [ ] Document HMAC secret key generation
- [ ] Add deployment guide (environment variables)
- [ ] Add testing guide (evaluation endpoints)

---

## Files Summary

**Corrected:**
- `docs/database-schema.md` - 9 tables, all PII encrypted, timezone-aware, async-ready
- `docs/api-contracts.md` - 11 REST + 1 WebSocket, auth documented, PII handling defined

**New:**
- `docs/SCHEMA-API-REVIEW-DECISIONS.md` - Decisions & unresolved assumptions

**Preserved:**
- `docs/database-schema-OLD.md` - Original for reference
- `docs/api-contracts-OLD.md` - Original for reference

---

## Next Steps

**Immediate:**
1. Review corrected documents
2. Confirm decisions are acceptable
3. Clarify unresolved assumptions (if needed)

**After Approval:**
1. Begin Milestone 3: Backend Setup & TMS Integration
2. Implement corrected database schema
3. Implement corrected API contracts
4. Write tests for deduplication, idempotency, PII encryption

**Estimated Duration:** 2-3 days for backend core (models + API + tests)

---

## Questions for Stakeholders

1. **Customer phone verification:** Which SMS provider for production? (Twilio, AWS SNS, other?)
2. **TMS webhook signing:** Does TMS support HMAC signatures? (Ask Karan)
3. **Opt-out scope:** Is customer opt-out permanent, or can they re-engage after time period?
4. **Multiple NDRs per AWB:** Should we start new conversation per NDR attempt, or reuse existing?
5. **Timeout reconciliation frequency:** 15 min acceptable, or should we poll more aggressively after timeout?

---

**Review Status:** ✅ Complete - Awaiting approval

**Documents Updated:** 3 (schema, API, decisions)

**Implementation Ready:** Yes (all corrections documented, no blocking issues)
