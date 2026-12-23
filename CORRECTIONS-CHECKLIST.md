# Technical Corrections Checklist

## Database Schema (17 fixes)

- [x] 1. Renamed `Message.metadata` → `message_metadata` (avoid SQLAlchemy reserved attr)
- [x] 2. Customer ID: Random UUID (not SHA256 of phone)
- [x] 3. Phone lookup: HMAC-SHA256 with secret key (not plain SHA256)
- [x] 4. Shipment/NDR separation: 1:N relationship (multiple NDR attempts per AWB)
- [x] 5. Conversation links to NDR event (not shipment)
- [x] 6. Monetary fields: `Numeric(10, 2)` (not Float)
- [x] 7. Timestamps: `DateTime(timezone=True)` - UTC storage, IST display
- [x] 8. Duplicate indexes removed (only one per column/composite)
- [x] 9. Missing imports added (UUID, JSONB, ENUM, func)
- [x] 10. AsyncSession usage documented
- [x] 11. Transaction management moved to service layer (not models)
- [x] 12. ALL PII fields identified (11 fields across 7 tables)
- [x] 13. ALL PII fields encrypted (Fernet + HMAC)
- [x] 14. PII access control defined (ops vs customer)
- [x] 15. Retention policies reconciled (90 days for all business data)
- [x] 16. ConversationOutcome: 1:N (multiple TMS write attempts)
- [x] 17. Deduplication: Race-safe with UniqueConstraint + ON CONFLICT
- [x] 18. TMS idempotency: Status enum (pending/in_progress/success/timeout/failed)

## API Contracts (11 fixes)

- [x] 1. Customer authentication: Labeled as demo-only (pilot accepts unauthenticated)
- [x] 2. Conversation retrieval authorization: UUID-based for pilot, phone OTP for production
- [x] 3. WebSocket authorization: UUID-based for pilot, JWT for production
- [x] 4. Webhook authentication: IP whitelist for pilot, HMAC for production
- [x] 5. Evaluation endpoints: Removed caller-supplied TMS credentials (use server-side)
- [x] 6. TMS timeout behavior: Do NOT retry, reconcile later by polling
- [x] 7. Unknown TMS outcomes: Mark as UNKNOWN, reconcile by polling shipment state
- [x] 8. Dashboard metrics: Use IST date boundaries (ist_today_start/end functions)
- [x] 9. Rescue count definition: tms_status=SUCCESS and action in [reattempt, address_update, prepaid]
- [x] 10. PII exposure reviewed: Ops decrypt PII, customer only own PII, logs never plaintext
- [x] 11. Endpoint inventory verified: 11 REST + 1 WebSocket + 7 events (consistent)

## Decisions Made (10 key decisions)

- [x] 1. Shipment/NDR separation (1:N) - handles future multiple attempts
- [x] 2. Customer ID: Random UUID + HMAC phone lookup (secure, deterministic)
- [x] 3. ConversationOutcome 1:N (tracks multiple TMS write attempts)
- [x] 4. Pilot security gaps documented (demo-only labels)
- [x] 5. PII encryption: Fernet (simple, authenticated)
- [x] 6. Timezone: UTC storage, IST display (industry standard)
- [x] 7. TMS timeout: Reconcile (don't retry) - safety over speed
- [x] 8. Retention: 90 days for all (conversations, messages, outcomes, timeline)
- [x] 9. Race-safe deduplication: UniqueConstraint + INSERT ON CONFLICT
- [x] 10. Transaction management: Service layer only (not models)

## Unresolved Assumptions (10 - none blocking pilot)

- [ ] 1. TMS webhook authentication (ask Karan if HMAC support available)
- [ ] 2. Multiple NDRs per AWB behavior (new conversation per attempt? reuse existing?)
- [ ] 3. Customer phone verification (SMS provider for production)
- [ ] 4. PII encryption key rotation (strategy for production)
- [ ] 5. TMS reconciliation frequency (15 min acceptable?)
- [ ] 6. Customer opt-out scope (permanent vs time-limited)
- [ ] 7. Dashboard timezone (IST-only acceptable?)
- [ ] 8. Message encryption performance (load test with 100 concurrent conversations)
- [ ] 9. HMAC secret key management (never rotate, or migration strategy?)
- [ ] 10. Evaluation endpoints (disable in production deployment)

## Files Updated

- [x] `docs/database-schema.md` - Replaced with corrected version
- [x] `docs/api-contracts.md` - Replaced with corrected version
- [x] `docs/SCHEMA-API-REVIEW-DECISIONS.md` - New (decisions & assumptions)
- [x] `SCHEMA-API-CORRECTIONS-SUMMARY.md` - New (executive summary)
- [x] `CORRECTIONS-CHECKLIST.md` - New (this file)

## Next Actions

**Review:**
1. Read corrected `docs/database-schema.md`
2. Read corrected `docs/api-contracts.md`
3. Review `docs/SCHEMA-API-REVIEW-DECISIONS.md` for unresolved assumptions

**After Approval:**
1. Begin Milestone 3: Backend Setup & TMS Integration
2. Implement SQLAlchemy async models
3. Implement PII service (Fernet + HMAC)
4. Implement FastAPI routers
5. Write tests (deduplication, idempotency, PII encryption)

**Timeline:** 2-3 days for backend core

---

**Status:** ✅ All corrections applied, ready for implementation

**Blocking Issues:** None (all unresolved assumptions have acceptable defaults for pilot)
