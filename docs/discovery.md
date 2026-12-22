# Discovery Document: Dellivery NDR Rescue Platform

**Technology Stack Update:** Backend will use Python + FastAPI + SQLAlchemy instead of Node.js + Express + Prisma. All architectural decisions remain valid.

## Users

**Operations Team (40 employees)** — NDR desk in Gurugram that manually calls customers. Need full conversation visibility and takeover capability.

**Operations Head** — Requires metrics dashboard: rescue rate, resolution time, cost per rescued shipment, RTO impact.

**Customers** — COD order recipients resolving delivery failures via web chat in English, Hindi, Hinglish, or Tamil.

## Existing Workflow

Current process: Courier fails delivery (18% of COD orders) → TMS logs NDR → Ops receives spreadsheet → Manual calling reaches 35% of customers → Manual TMS data entry → ₹150-₹200 RTO cost per failure.

**Pain Points:** Delayed contact (often post-RTO decision), low reach, manual repetitive work, language barriers, unauthorized promises risk, no metrics visibility.

## Business Problem

31% RTO rate on pilot brands causes revenue loss and brand churn at ₹150-₹200 per RTO across 2,000 D2C brands. Operations team cannot scale, cannot meet 30-minute response SLA, and lacks multilingual support.

## Success Metrics (4-week pilot)

**Primary:**
- RTO rate: 31% → below 24%
- Re-attempt success: > 70%
- Median resolution time: < 2 hours
- Cost per rescue: < ₹10

**Operational:** Customer reach within 30 minutes, rescue rate tracking, conversation metrics (contacted, resolved, rescued, resolution time).

**Quality:** Zero unauthorized promises, 100% STOP compliance, zero double-bookings.

## Scope

**In Scope:**
- Web-based customer chat with AI agent (multilingual: English, Hindi, Hinglish, Tamil)
- TMS integration: Poll NDR events (paginated), webhook backup, write resolution actions (reattempt, address update, prepaid conversion, RTO, opt-out)
- Conversation engine: Intent classification, information extraction, deterministic validation (dates, pincodes, slots), state management
- Operations dashboard: Shipment list, search/filter, conversation history, metrics, human takeover
- Compliance: PII masking before LLM, STOP enforcement, no unauthorized promises
- Evaluation: Mandatory endpoints for automated testing, harness with 300 sample conversations

**Dataset:** 2,000 NDR events (38% CUSTOMER_NOT_REACHABLE, 23% ADDRESS_ISSUE, 13.5% FUTURE_DELIVERY_REQUESTED, 13% CUSTOMER_REFUSED, 12% COD_NOT_READY), 300 gold conversations (9 action types).

## Non-Scope

Out of scope: SMS/WhatsApp outbound notifications, payment processing, discounts, multi-turn complex negotiations, courier integration, customer authentication, brand-specific customization, mobile app, advanced analytics.

Deferred: Automated outbound messaging, predictive NDR modeling, A/B testing.

## Risks

**Critical Risks:**
1. **TMS Rate Limit (30 req/min):** Polling 2,000 NDRs requires 40 requests (50/page). Full scan every 30 seconds is impossible. *Mitigation:* Webhook-driven processing with periodic polling for missed events, deduplicate via processed_ndr_ids table.
2. **Idempotency Failures:** Network timeout during TMS write may cause duplicate courier runs. *Mitigation:* Mandatory Idempotency-Key, reconciliation via GET before retry.
3. **PII Exposure:** Customer data to third-party LLM violates legal. *Mitigation:* Token replacement before LLM calls.
4. **Compliance Violations:** AI promises discounts. *Mitigation:* Hard constraints in backend, no LLM-based authorization.
5. **LLM Accuracy:** Wrong intent → wrong TMS action. *Mitigation:* Deterministic validation layer, evaluation harness (300 cases).

**Medium Risks:** TMS 500 errors (exponential backoff), language detection (multilingual LLM), human takeover conflicts (state lock), cost overrun (monitor tokens).

## Key Design Decisions

1. **Webhook Primary, Polling Backup:** TMS webhooks notify new NDRs. Polling (every 5 minutes) catches missed events. Deduplication via database tracking.
2. **In-App Reminders Only:** Web chat reminders visible if customer remains on page. No outbound SMS/WhatsApp. If customer closes browser, reminder not delivered (escalate to ops after timeout).
3. **State Machine Architecture:** Explicit conversation states (LANGUAGE_DETECTION → INTENT_CLASSIFICATION → INFORMATION_GATHERING → VALIDATION → CONFIRMATION → TMS_WRITE → CLOSED) for predictable behavior.
4. **Deterministic Validation:** Backend code validates dates (today to +3 days, no Sundays, IST), pincodes (TMS API), slots (enum). LLM only for NLU and response generation.
5. **9 Action Types:** reattempt (32%), address_update (18%), prepaid (10%), rto (9%), no_reply (7%), close_politely (7%), redirect (6%), no_promise (6%), opt_out (5%). All must be correctly classified.

## Open Questions

1. **Customer Chat Access:** How do customers reach the chat? SMS link with AWB token? Manual URL entry? (Assumed: Manual entry for pilot)
2. **LLM Provider:** OpenAI GPT-4o vs Anthropic Claude vs other? (Assumed: OpenAI GPT-4o)
3. **Brand Policies:** Uniform prepaid eligibility or brand-specific? (Assumed: Uniform for pilot)
4. **Conversation Timeout:** Escalate after how long? (Assumed: 2 hours aligns with KPI)
5. **Authentication:** Dashboard login required? (Assumed: Simple API key for pilot)
6. **Deployment:** Local staging vs cloud? (Assumed: Local + Docker for pilot)
7. **Human Takeover UI:** Same chat interface or separate ops input? (Assumed: Unified interface)
8. **Webhook URL:** Public endpoint available? (Assumed: Focus on polling if no public URL)
