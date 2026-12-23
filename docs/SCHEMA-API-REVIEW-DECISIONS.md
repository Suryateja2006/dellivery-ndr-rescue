# Schema & API Review - Decisions & Unresolved Assumptions

## Database Schema Decisions

### ✅ Resolved

1. **Customer ID:** Random UUID (not SHA256 of phone)
2. **Phone Lookup:** HMAC-SHA256(phone, secret_key) for deterministic lookups
3. **AWB-NDR Cardinality:** 1:N (Shipment → NDR Events) - dataset shows 1:1, but TMS spec allows multiple attempts
4. **Float→Numeric:** All monetary fields use `Numeric(10, 2)`
5. **Timestamps:** All `DateTime(timezone=True)` - UTC storage, IST display in service layer
6. **Duplicate Indexes:** Removed (only one index per column/composite)
7. **Missing Imports:** Added (UUID, JSONB, ENUM, func)
8. **AsyncSession:** All models use async patterns, service layer manages transactions
9. **Transaction Management:** Moved from models to service layer
10. **PII Fields Identified:**
    - customers: `phone_encrypted`, `phone_lookup`, `name_encrypted`
    - shipments: `address_line1_encrypted`, `address_city_encrypted`
    - ndr_events: `customer_name_encrypted`, `courier_remark` (3rd party)
    - conversations: `pii_token_map_encrypted`
    - messages: `text_encrypted` (ALL messages)
    - conversation_outcomes: `parameters_encrypted`
    - timeline_events: `description_encrypted`
11. **PII Access Control:**
    - Ops Dashboard: Decrypt and view (authorized)
    - Customer Chat: No access to other customers' PII
    - API Responses: Decrypt on-demand, never log
    - Database: All encrypted at rest
12. **Retention Policy Reconciled:** 90 days for all business data (conversations, messages, outcomes, timeline, shipments, customers)
13. **ConversationOutcome:** 1:N (multiple TMS write attempts tracked per conversation)
14. **Deduplication:** Race-safe with `UniqueConstraint('ndr_id')` + `INSERT ... ON CONFLICT DO NOTHING`
15. **TMS Idempotency:** Status enum (`IN_FLIGHT`, `SUCCESS`, `TIMEOUT`, `FAILED`) tracks lifecycle
16. **Timeout Handling:** Do NOT retry on timeout - reconcile later by polling TMS shipment status
17. **`metadata` Renamed:** `Message.message_metadata` (avoid SQLAlchemy reserved attr)

---

## API Corrections Decisions

### ✅ Resolved

1. **Customer Authentication:**
   - **Decision:** Unauthenticated AWB access is **demo-only** (web chat for pilot)
   - **Production:** Would require SMS OTP or secure link with token
   - **Documented as:** "Pilot accepts unauthenticated AWB access - customer enters AWB manually"

2. **Conversation Retrieval Authorization:**
   - **Demo:** Anyone with conversation_id can retrieve (no auth)
   - **Production:** Verify requestor is customer (via phone OTP) or operator (via ops token)
   - **Documented as:** "Pilot: no customer auth - rely on conversation_id secrecy (UUID). Production: add customer phone verification."

3. **WebSocket Authorization:**
   - **Demo:** Anyone can connect to `/ws/chat/:conversation_id` (no auth check)
   - **Production:** Verify JWT token or customer phone before allowing WebSocket connection
   - **Documented as:** "Pilot: UUID-based access control only. Production: add JWT verification."

4. **Webhook Authentication:**
   - **TMS Capability:** Unknown from dataset/transcript
   - **Decision:** Accept unsigned webhooks for pilot (validate source IP if possible)
   - **Production:** Add HMAC signature verification if TMS supports it
   - **Documented as:** "Pilot: IP whitelist only. Production: implement HMAC if TMS provides signing key."

5. **Evaluation Endpoints - TMS Credentials:**
   - **Removed:** Caller-supplied TMS credentials from eval requests
   - **Decision:** Use server-side TMS credentials (from env vars)
   - **Rationale:** Eval endpoints for automated testing, not for external users to supply their own TMS keys

6. **TMS Timeouts - Behavior Defined:**
   - **If Timeout:** Mark idempotency record as `TIMEOUT` status
   - **Do NOT Retry:** Could cause duplicate TMS operations
   - **Reconciliation:** Background job polls TMS to verify if operation succeeded
   - **User-Facing:** Show "Processing, please wait" until reconciliation confirms
   - **Documented in:** Idempotency section of schema doc

7. **Unknown TMS Write Outcomes:**
   - **Scenario:** TMS returns 200 but unclear if operation succeeded
   - **Decision:** Mark as `UNKNOWN` status, reconcile by polling shipment state
   - **Dashboard:** Show "Pending verification" until reconciled

8. **Dashboard Metric Aggregation:**
   - **IST Date Boundaries:** Use `ist_today_start()` and `ist_today_end()` utility functions
   - **Counts:** Aggregate by conversation `created_at` timestamp (when conversation started)
   - **Rescued:** Count outcomes with `tms_status=SUCCESS` and `action` in `['reattempt', 'address_update', 'prepaid']`
   - **Documented in:** IST Timezone Handling section

9. **PII Exposure in API Responses:**
   - **Decision:** Decrypt PII only in service layer, never in API response logging
   - **Ops Dashboard Responses:** Include decrypted PII (customer name, phone, address) - authorized access
   - **Customer Chat Responses:** Only show customer's own PII, never other customers'
   - **Timeline/Logs:** Always use encrypted description, never log plaintext PII
   - **Documented in:** PII Protection Summary

10. **Endpoint Request/Response Formats:**
    - **Verified against assignment:** Customer chat (POST, GET, WS), ops dashboard (GET with filters), webhooks (POST), evaluation (POST)
    - **Deviations:** None - all endpoints match requirements
    - **Added:** Proper error responses (403 for opt-out, 409 for duplicate, 404 for not found)

11. **Complete Endpoint Inventory:**
    ```
    REST Endpoints: 11 total
    - POST /api/conversations (start conversation)
    - GET /api/conversations/:id (get conversation + messages)
    - POST /api/conversations/:id/takeover (operator takeover)
    - POST /api/conversations/:id/release (release takeover)
    - GET /api/ndr (list NDRs with filters, pagination)
    - GET /api/ndr/:awb (get single NDR)
    - GET /api/dashboard/metrics (KPIs for ops)
    - GET /api/dashboard/timeline/:awb (shipment timeline)
    - POST /webhooks/ndr (TMS webhook handler)
    - POST /api/eval/conversations (start eval conversation)
    - POST /api/eval/conversations/:id/messages (send eval message)
    
    WebSocket Endpoints: 1
    - WS /ws/chat/:conversation_id (bidirectional messaging)
    
    WebSocket Events: 7
    - Client→Server: customer_message, typing
    - Server→Client: ai_message, operator_message, status_update, conversation_closed, error
    ```

---

## Unresolved Assumptions (Require Clarification)

### 1. TMS Webhook Authentication

**Assumption:** TMS does not support webhook signing (no mention in transcript/docs)

**Risk:** Malicious webhooks could spam NDR processing

**Mitigation:** IP whitelist for pilot, ask TMS team about HMAC support for production

**Action:** Ask Karan (TMS engineer) if webhook signature available

---

### 2. Multiple NDRs per AWB in Production

**Assumption:** Dataset shows 1 NDR per AWB, but TMS spec (`attempt_no` field) suggests multiple attempts possible

**Risk:** If multiple NDRs arrive for same AWB, schema handles it, but conversation logic may need adjustment

**Current Design:** Shipment 1:N NDR Events, Conversation 1:1 NDR Event (one conversation per attempt)

**Question:** Should we start a new conversation for each NDR attempt, or reuse existing conversation?

**Current Decision:** New conversation per NDR attempt (conservative approach)

**Action:** Clarify with Ritu if same customer should see one continuous conversation or separate conversations per attempt

---

### 3. Customer Phone Verification for Production

**Assumption:** Production customer chat would use SMS OTP to verify phone number before allowing access

**Risk:** Without verification, anyone with AWB can access conversation (privacy concern)

**Pilot:** Acceptable (internal testing)

**Production:** Need SMS provider integration (Twilio, AWS SNS, etc.)

**Action:** Decide on SMS provider before production launch

---

### 4. PII Encryption Key Rotation

**Assumption:** Encryption key (`PII_ENCRYPTION_KEY`) is static for pilot

**Risk:** If key compromised, all historical PII exposed

**Production Need:** Key rotation strategy (re-encrypt all records with new key)

**Action:** Design key rotation process before production (not needed for 5-day pilot)

---

### 5. TMS Reconciliation Frequency

**Assumption:** Timeout reconciliation job runs every 15 minutes

**Risk:** Customers see "Processing..." for up to 15 minutes if timeout occurs

**Alternative:** Poll immediately after timeout, then every 5 min for 30 min max

**Action:** Tune based on pilot metrics (how often do timeouts occur?)

---

### 6. Customer Opt-Out Scope

**Assumption:** Opt-out is permanent and phone-wide (all future shipments blocked)

**Risk:** Customer may opt out during one bad experience but want future communications

**Current Design:** Permanent opt-out at phone number level

**Alternative:** Opt-out per brand? Time-limited opt-out (90 days)?

**Action:** Confirm with legal/Ritu if opt-out is permanent or has exceptions

---

### 7. Dashboard Timezone Display

**Assumption:** All dashboard timestamps shown in IST

**Risk:** Ops team in different timezone gets confused

**Current Design:** Store UTC, convert to IST before display

**Alternative:** Let user select timezone preference

**Action:** Confirm IST-only is acceptable for pilot

---

### 8. Message Encryption Performance

**Assumption:** Fernet encryption/decryption fast enough for real-time chat

**Risk:** 100 concurrent conversations × 10 messages each = 1000 decrypt ops per second

**Mitigation:** Use async Fernet, consider caching decrypted messages in Redis for active conversations

**Action:** Load test with 100 concurrent conversations

---

### 9. HMAC Secret Key Management

**Assumption:** HMAC secret for phone lookups stored in environment variable

**Risk:** If secret changes, all phone lookups break (can't find existing customers)

**Mitigation:** Never rotate HMAC secret (or implement migration to re-hash all records)

**Action:** Document HMAC secret as "permanent" in deployment guide

---

### 10. Evaluation Endpoints - Production Behavior

**Assumption:** Eval endpoints disabled in production (`ENABLE_EVAL_ENDPOINTS=false`)

**Risk:** If accidentally enabled, could bypass opt-out checks

**Current Design:** Env var check, disabled by default

**Alternative:** Separate deployment for evaluation environment

**Action:** Confirm eval endpoints never deployed to production

---

## Summary

**Resolved:** 17 database corrections, 11 API corrections

**Unresolved:** 10 assumptions requiring stakeholder clarification (mostly production concerns, not pilot blockers)

**Pilot-Blocking:** None (all unresolved assumptions have acceptable defaults for 5-day pilot)

**Production-Blocking:** Items 2, 3, 4, 6, 10 (require decisions before launch)

---

## Next Actions

1. ✅ Update database schema doc with corrections
2. ⏳ Update API contracts doc with corrections (IN PROGRESS)
3. ⏳ Create decision log for stakeholders
4. ⏳ Begin Milestone 3 implementation with corrected schema
