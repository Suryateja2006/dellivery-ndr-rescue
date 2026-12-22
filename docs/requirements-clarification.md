# Requirements Clarification - Open Questions

## Critical Decisions Needed Before Implementation

### 1. Customer Chat Access Flow
**Question:** How do customers access the web chat interface?

**Options:**
- A) SMS with link containing AWB token (e.g., "Your delivery failed. Chat: https://dellivery.com/chat/DLVXXX")
- B) Customer manually navigates to URL and enters AWB
- C) Out of scope for pilot — assume operations team shares link manually
- D) Other mechanism?

**Impact:** Affects authentication, session creation, and security model

**Recommendation:** Start with Option B (manual AWB entry) for pilot simplicity, design for Option A in future.

---

### 2. Conversation Timeout and Escalation
**Question:** How long before escalating no-reply conversations to operations team?

**Options:**
- A) Escalate after 2 hours (aligns with median resolution time KPI)
- B) Escalate after 24 hours (wait for reminder response)
- C) Escalate after 48 hours (give customer more time)
- D) Configurable per brand

**Impact:** Affects reminder timing, operations team workload, and customer experience

**Recommendation:** Send reminder after 1 hour of no response, escalate after 2 hours total (aligns with KPI).

---

### 3. Reminder Timing
**Question:** When should the system send one reminder to non-responsive customers?

**Options:**
- A) After 30 minutes of no response
- B) After 1 hour of no response
- C) After 4 hours of no response
- D) Configurable

**Impact:** Balance between customer engagement and not being perceived as spam

**Recommendation:** After 1 hour (gives customer time to see initial message without being too aggressive).

---

### 4. Human Takeover Interface
**Question:** When operations employee takes over a conversation, what interface do they use?

**Options:**
- A) Same chat interface (operations sees customer messages, types in same input box)
- B) Separate operations input box in dashboard (dual interface)
- C) Operations can only view, then contact customer separately via phone
- D) Operations sends templated messages via dropdown

**Impact:** UI design complexity, real-time synchronization requirements

**Recommendation:** Option A (unified interface with role indicator) for seamless customer experience.

---

### 5. LLM Provider and Model
**Question:** Which LLM API should we integrate with?

**Options:**
- A) OpenAI GPT-4 (excellent multilingual support, structured outputs)
- B) Anthropic Claude (strong safety features)
- C) Google Gemini (good Hindi/Tamil support)
- D) Provider-agnostic with adapter pattern
- E) Your preference/budget constraints?

**Impact:** Cost per conversation, accuracy, latency, PII handling

**Recommendation:** Use OpenAI GPT-4o with provider-agnostic service layer for flexibility.

---

**Note on Technology Stack:**
- Backend: Python + FastAPI (async-native, excellent for concurrent TMS API calls and WebSocket connections)
- ORM: SQLAlchemy (Python equivalent of Prisma, mature and well-documented)
- All architecture patterns (rate limiting, polling, webhooks, state machine) remain unchanged

---

### 6. Deployment Environment
**Question:** Where should this application be deployed for pilot?

**Options:**
- A) AWS (EC2, RDS, ECS)
- B) Google Cloud (GCE, Cloud SQL, Cloud Run)
- C) Azure (VMs, SQL, Container Instances)
- D) Local staging environment for now
- E) Specific preference?

**Impact:** Infrastructure setup, CI/CD, monitoring, costs

**Recommendation:** Develop locally, provide Docker Compose setup for easy staging deployment. Document cloud deployment separately.

---

### 7. Operations Dashboard Authentication
**Question:** Do operations users need login/authentication?

**Options:**
- A) Yes — implement JWT-based auth with user accounts
- B) Yes — use simple API key auth (ops team shares one key)
- C) No — internal network only, no auth needed
- D) To be decided post-pilot

**Impact:** Security, user management, session handling

**Recommendation:** Option B for pilot (simple API key in env vars), design for Option A in production.

---

### 8. Brand-Specific Policies
**Question:** Do different brands have different rules for prepaid conversion eligibility?

**Example scenarios:**
- Brand A: Always allow prepaid conversion for COD orders
- Brand B: Only allow prepaid for orders under ₹1000
- Brand C: Never allow prepaid conversion

**Impact:** Database schema (brand_configs table), business logic complexity

**Recommendation:** Assume uniform policy for pilot (all brands allow prepaid conversion). Add brand_configs table for future customization.

---

### 9. Webhook vs Polling Strategy
**Question:** Should we implement webhook registration or rely on polling?

**Context from kickoff:** "There's a webhook too but honestly it drops events sometimes, so poll anyway."

**Options:**
- A) Polling only (every 30 seconds)
- B) Webhooks + polling fallback
- C) Webhooks only (risk of dropped events)

**Impact:** Real-time response vs reliability tradeoff

**Recommendation:** Polling as primary mechanism (every 30 seconds), register webhook as secondary notification. Polling ensures no dropped events.

---

### 10. PII Masking Strategy
**Question:** How should we mask PII before sending to LLM?

**PII to protect:**
- Customer phone number
- Customer name (optional — name may be needed for personalization)
- Full address (line1, landmark)
- Email (if added later)

**Options:**
- A) Replace with tokens (e.g., phone → "PHONE_12345", address → "ADDRESS_12345")
- B) Redact completely (replace with [REDACTED])
- C) Send only customer messages without metadata
- D) Use PII detection library to identify and mask dynamically

**Impact:** LLM accuracy vs privacy tradeoff

**Recommendation:** Option A (token replacement) — send conversation with tokens, replace tokens in final TMS write-back. Maintain token mapping in database.

---

### 11. Date Parsing and Timezone
**Question:** How should we handle date references and timezone?

**Examples from dataset:**
- "parso" (day after tomorrow)
- "tomorrow"
- "Monday"
- "23rd December"

**Considerations:**
- TMS requires dates in YYYY-MM-DD format
- Kickoff mentions IST (Indian Standard Time)
- NDR attempted_at timestamps are in UTC

**Impact:** Date calculation correctness, Sunday rejection logic

**Recommendation:** 
- Server timezone: IST (Asia/Kolkata)
- Parse relative dates ("parso", "tomorrow") to day_offset (0-3)
- Parse absolute dates to IST date, calculate offset from today
- Reject Sundays and dates beyond 3 days

---

### 12. TMS Error Reconciliation
**Question:** When TMS write fails with uncertain result (network timeout, 500 error), how should we reconcile?

**Scenario:**
1. Send POST /v1/shipments/{awb}/reattempt with idempotency key
2. Network timeout (no response received)
3. Unknown if TMS accepted the request or not

**Options:**
- A) Retry with same idempotency key (safe but may delay resolution)
- B) Poll GET /v1/shipments/{awb} to check if reattempt was recorded
- C) Ask operations team to manually verify
- D) Mark as "uncertain" and escalate to ops

**Impact:** Double-booking risk vs resolution speed

**Recommendation:** Option B — poll GET /v1/shipments/{awb} to check shipment status before retrying with same idempotency key.

---

## Assumptions for Pilot (Unless Clarified Otherwise)

1. **Customer Chat Access:** Customers manually navigate to URL and enter AWB (no SMS integration)
2. **Conversation Timeout:** 2 hours before escalation to ops
3. **Reminder Timing:** 1 hour after initial message if no response
4. **Human Takeover:** Unified chat interface with role indicator
5. **LLM Provider:** OpenAI GPT-4o with provider-agnostic adapter
6. **Deployment:** Local development + Docker Compose for staging
7. **Authentication:** Simple API key for operations dashboard
8. **Brand Policies:** Uniform prepaid conversion policy (all brands allow)
9. **TMS Integration:** Polling primary (30s interval), webhook secondary
10. **PII Masking:** Token replacement strategy
11. **Timezone:** IST for all date calculations
12. **TMS Reconciliation:** Poll shipment status on uncertain writes

## Non-Functional Requirements (Inferred)

### Performance
- **Customer Chat Response Time:** < 3 seconds for AI response
- **Dashboard Load Time:** < 2 seconds for metrics view
- **TMS API Response Time:** Expect 200-500ms, handle up to 5s timeout
- **Concurrent Conversations:** Support 100 simultaneous active conversations

### Scalability
- **NDR Volume:** 2,000 events is seed data; expect 5,000-10,000 NDRs/day in production
- **Operations Users:** 40 concurrent dashboard users
- **Database:** PostgreSQL with proper indexing for sub-second queries

### Reliability
- **Uptime:** 99% availability (pilot SLA)
- **Data Consistency:** Zero conversation state corruption
- **Idempotency:** 100% protection against duplicate TMS writes
- **Error Recovery:** Automatic retry with exponential backoff for transient failures

### Security
- **PII Protection:** Zero PII in LLM API logs (verified via audit)
- **API Keys:** Environment variables only (never in code/git)
- **Input Validation:** Sanitize all customer messages before processing
- **Rate Limiting:** Internal rate limiting to protect TMS (30 req/min)

### Observability
- **Logging:** Structured JSON logs with request IDs
- **Metrics:** Prometheus-compatible metrics for dashboard KPIs
- **Alerting:** Console logs for now, design for external alerting later
- **Audit Trail:** Complete conversation and TMS operation history in database

## Preliminary Cost Estimate (Pilot - 1 month)

**⚠️ IMPORTANT:** This is a preliminary estimate based on assumptions. Actual costs will vary based on:
- Real conversation lengths (messages per conversation)
- Actual token usage per LLM call
- Customer response rate
- Rescue rate achieved
- Infrastructure choices

**Do NOT treat these figures as verified results. This is planning guidance only.**

---

### LLM API Cost Estimate (OpenAI GPT-4o)

**Pricing (as of Jan 2025):**
- Input: $5 per 1M tokens
- Output: $15 per 1M tokens
- Context window: 128K tokens

**Assumptions:**
- 2,000 NDRs/day
- 70% customer response rate = 1,400 conversations/day
- Average 3 customer messages per conversation
- Average 4 LLM API calls per conversation (language detection, intent classification, information extraction, response generation)
- Average 500 tokens input + 200 tokens output per call

**Calculation:**
```
Daily LLM calls: 1,400 conversations × 4 calls = 5,600 calls
Daily tokens: 5,600 × (500 input + 200 output) = 2.8M input + 1.12M output
Daily cost: (2.8M × $5) + (1.12M × $15) / 1M = $14 + $16.80 = $30.80
Monthly cost: $30.80 × 30 = ~$924
```

**Cost per rescued shipment:**
```
Assuming 60% rescue rate: 1,400 × 0.6 = 840 rescues/day
Cost per rescue: $30.80 / 840 = $0.037 ≈ ₹3.1 per rescue
```

**Target:** Under ₹10 per rescued shipment  
**Estimate:** ₹3.1 per rescue  
**Margin:** ₹6.9 buffer (~69% under target)

---

### Infrastructure Cost Estimate

**AWS (example configuration):**
- EC2 t3.medium (2 vCPU, 4GB RAM): $30/month
- RDS PostgreSQL db.t3.micro (1 vCPU, 1GB RAM): $15/month
- Load Balancer (if needed): $16/month
- Data transfer: $10/month
- S3 storage (logs, backups): $5/month
- **Total infrastructure:** ~$76/month

**Alternative (cost-optimized):**
- Single server deployment (Node.js + PostgreSQL on one EC2 instance)
- t3.small instance: $15/month
- Minimal storage and transfer: $5/month
- **Total:** ~$20/month

---

### Total Pilot Cost Estimate

**Scenario A (Full AWS setup):**
- LLM API: $924/month
- Infrastructure: $76/month
- **Total: ~$1,000/month (₹84,000)**

**Scenario B (Cost-optimized):**
- LLM API: $924/month
- Infrastructure: $20/month
- **Total: ~$944/month (₹79,000)**

---

### Cost Assumptions & Limitations

**Assumptions:**
1. **Customer response rate = 70%**
   - Reality: May be lower if customers don't open chat (see customer-reminder-strategy.md)
   - If only 50% respond: LLM costs drop 29%, but rescue rate also drops

2. **Average 4 LLM calls per conversation**
   - Reality: May vary (simple reattempt = 3 calls, complex address update = 6 calls)
   - Edge cases (redirect, validation loops) may increase calls per conversation

3. **Average 500 input + 200 output tokens per call**
   - Reality: Depends on prompt engineering
   - Multilingual prompts (Hindi/Tamil examples) may increase token usage
   - Conversation history in context increases tokens over time

4. **60% rescue rate**
   - Reality: Unknown until pilot runs
   - Client target: RTO rate 31% → 24% (not same as rescue rate)
   - If rescue rate is lower, cost per rescue increases proportionally

5. **Pricing stability**
   - OpenAI pricing may change
   - Alternative models (Claude, Gemini) have different pricing
   - Cost estimate assumes OpenAI GPT-4o pricing as of Jan 2025

---

### Cost Risk Factors

**Upside Risks (costs higher than estimated):**
1. **Low customer response rate:** If < 50% of customers open chat, more escalations to ops, but LLM costs also lower
2. **Complex conversations:** More validation loops, re-asks increase LLM calls
3. **High token usage:** Longer prompts, conversation context accumulation
4. **Model choice:** GPT-4 (not 4o) is 2x more expensive

**Downside Risks (costs lower than estimated):**
1. **Prompt optimization:** Reduce token usage through better prompts
2. **Early termination:** Many conversations end quickly (opt-out, simple reattempt)
3. **Caching:** Reuse language detection results, reduce redundant calls
4. **Alternative models:** Gemini Pro or Claude Haiku may be cheaper

---

### Monitoring & Optimization

**Required Metrics:**
1. **Actual token usage per conversation** (measure in pilot)
2. **LLM calls per conversation** (by action type)
3. **Daily LLM API spend** (monitor budget)
4. **Cost per rescued shipment** (track vs ₹10 target)

**Optimization Strategies:**
1. Cache language detection results (avoid re-detecting same customer)
2. Use shorter prompts for simple scenarios (reattempt vs address update)
3. Batch operations where possible (though real-time requirement limits this)
4. Consider cheaper models for non-critical tasks (language detection vs response generation)

---

### Summary

**Preliminary Estimate:** ₹3.1 per rescued shipment (69% under ₹10 target)

**Confidence Level:** Low — Based on untested assumptions

**Recommendation:** 
1. Build cost tracking into pilot from day 1
2. Measure actual token usage in first week
3. Revise estimate based on real data
4. Optimize prompts if costs exceed budget
5. Prepare fallback plan if costs approach ₹10 target

---

## Next Steps After Approval

Once these questions are clarified, we can proceed to **Milestone 2:**
1. Design system architecture diagram
2. Design database schema (Prisma models)
3. Document API contracts
4. Plan conversation state machine
5. Design AI agent orchestration flow
