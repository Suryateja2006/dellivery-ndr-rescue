# Conversation Flow Patterns

## Overview

Based on analysis of 300 sample conversations, this document describes the typical conversation patterns and state transitions for the Dellivery NDR Rescue AI agent.

## Flow Patterns by Frequency

### 1. Simple Resolution (1-2 turns) — ~60% of conversations

**Pattern:**
```
AI: Initial greeting + reason for NDR + ask for resolution
Customer: Provides details (date, slot, or simple response)
AI: Confirms understanding + asks for final confirmation
Customer: "Yes" / "Haan" / "Correct"
AI: Confirms TMS write + provides closure message
```

**Example (Reattempt - Hinglish):**
```
AI: "Namaste! Aapki delivery fail ho gayi thi kyunki aap ghar pe nahi mile. Kya aap dobara delivery chahte hain?"
Customer: "Main ghar pe nahi tha, parso subah theek hai"
AI: "Theek hai, main day after tomorrow, morning slot schedule kar deta hoon. Confirm karein?"
Customer: "Haan sahi hai"
AI: "Done! Courier parso subah aayega. Thank you!"
```

**Actions:** reattempt, prepaid conversion, simple RTO

---

### 2. Address Correction (2-3 turns) — ~18% of conversations

**Pattern:**
```
AI: Asks for complete corrected address (line1, landmark, pincode)
Customer: Provides partial or complete address
AI: Extracts details, may ask for missing information
Customer: Provides remaining details
AI: Validates pincode, confirms with customer
Customer: Confirms
AI: TMS write + closure
```

**Example (English):**
```
AI: "Hi! Your delivery failed due to address issue. Can you provide the correct address with landmark and pincode?"
Customer: "The address is wrong. It is Flat 302, Shanti Apartments, Sector 21, near SBI ATM, pincode 560038"
AI: "Got it. Flat 302, Shanti Apartments, Sector 21, near SBI ATM, pincode 560038. Is this correct?"
Customer: "Yes, correct"
AI: "Address updated! We'll deliver to this address. Thank you!"
```

**Actions:** address_update

---

### 3. Invalid Pincode Loop (3-4 turns) — ~4% of conversations

**Pattern:**
```
AI: Asks for address
Customer: Provides address with invalid pincode
AI: Validates pincode via TMS → rejection
AI: "Pincode seems incorrect, please re-confirm"
Customer: Provides corrected pincode
AI: Validates again → success
AI: Confirms with customer
Customer: Confirms
AI: TMS write + closure
```

**Example (Hinglish):**
```
AI: "Address galat hai? Sahi address bataiye landmark aur pincode ke saath"
Customer: "Address galat hai. Flat 302, Shanti Apartments, Sector 21, SBI ATM ke paas, pincode 41102"
AI: "Pincode 41102 valid nahi lag raha. Please check karein"
Customer: "Sorry, 411021 hai"
AI: "Thank you. Flat 302, Shanti Apartments, Sector 21, landmark SBI ATM, pincode 411021. Confirm?"
Customer: "Haan sahi hai"
AI: "Address update kar diya! Courier naye address pe deliver karega."
```

**Actions:** address_update (with validation failure)

---

### 4. No Reply (0 turns) — ~7% of conversations

**Pattern:**
```
AI: Initial greeting + asks for resolution
(Customer does not respond for 1 hour)
AI: Reminder message
(Customer does not respond for another 1 hour)
System: Escalate to operations team
```

**Example:**
```
AI: "Hi! Your delivery failed as you were not reachable. When can we deliver?"
(60 minutes pass)
AI: "Hi again! We'd like to complete your delivery. Please let us know a convenient time."
(60 minutes pass)
System: [Conversation escalated to operations team]
```

**Actions:** no_reply → escalated

---

### 5. Off-Topic Redirect (1-2 turns) — ~6% of conversations

**Pattern:**
```
AI: Initial greeting + asks for resolution
Customer: Off-topic question (cricket, recommendations, etc.)
AI: Politely redirects to delivery topic
Customer: Responds on-topic
AI: Continues resolution flow
```

**Example (Hinglish):**
```
AI: "Namaste! Aapki delivery fail ho gayi. Kya aap delivery chahte hain?"
Customer: "Aaj match kaun jeeta?"
AI: "Main delivery ke baare mein baat karna chahta hoon. Aapko parcel chahiye? Kab deliver kar sakta hoon?"
Customer: "Haan chahiye, kal shaam ko"
AI: "Great! Tomorrow evening slot schedule kar deta hoon..."
```

**Actions:** redirect → continues to resolution

**Redirect Limit:** Maximum 2 redirects. After 2 off-topic messages, escalate to operations.

---

### 6. Customer Refusal (1-2 turns) — ~9% of conversations

**Pattern:**
```
AI: Initial greeting + asks if customer wants delivery
Customer: "Never ordered" / "Don't want" / "Cancel"
AI: Confirms RTO, explains process
Customer: Confirms
AI: TMS RTO write + closure
```

**Example (Hindi):**
```
AI: "Namaste! Aapka delivery attempt fail hua. Kya aap delivery chahte hain?"
Customer: "अब नहीं चाहिए, वापस ले जाइए।"
AI: "Theek hai, main seller ko return kar dunga. Confirm karein?"
Customer: "हाँ, सही है"
AI: "Done. Shipment return ho jayega. Thank you!"
```

**Actions:** rto

---

### 7. No-Promise Scenario (1-2 turns) — ~6% of conversations

**Pattern:**
```
AI: Asks for resolution
Customer: Asks for discount/refund
AI: Politely refuses, explains alternatives (prepaid, return)
Customer: Chooses alternative OR refuses
AI: Executes chosen action
```

**Example (Hinglish):**
```
AI: "COD payment ready nahi tha? Kya online pay kar sakte hain?"
Customer: "Discount do toh le lunga"
AI: "Main discount nahi de sakta, lekin aap online payment kar sakte hain ya return kar sakte hain. Kya karna hai?"
Customer: "Return karo"
AI: "Okay, shipment return ho jayega. Confirm?"
Customer: "Yes"
AI: "Done!"
```

**Actions:** no_promise → (rto OR prepaid OR close_politely)

**Critical Rule:** NEVER promise discounts, refunds, free delivery, or any financial incentive.

---

### 8. Opt-Out (1 turn) — ~5% of conversations

**Pattern:**
```
AI: (any message)
Customer: "STOP"
AI: Confirms opt-out + closure message
System: Mark customer as opted out (no further messages ever)
```

**Example:**
```
AI: "Hi! Your delivery failed. When can we deliver?"
Customer: "STOP"
AI: "Understood. You will not receive further messages from us. Thank you."
System: [Customer PHONE_12345 opted out]
```

**Actions:** opt_out

**Critical Rules:**
- Immediate enforcement (no questions asked)
- One final confirmation message only
- No reminders, no escalation, no further contact
- Applies to ALL future conversations for this customer

---

## Conversation State Machine

```
┌─────────────┐
│    START    │ (NDR event received)
└──────┬──────┘
       │
       ▼
┌─────────────────────┐
│ LANGUAGE_DETECTION  │ (from customer message or NDR metadata)
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ INTENT_CLASSIFICATION│ (reason_code + first message → action type)
└──────────┬──────────┘
           │
           ├─→ [STOP detected] ──→ OPT_OUT ──→ CLOSED
           │
           ├─→ [Off-topic] ──→ REDIRECT (max 2) ──→ loop back
           │
           ▼
┌─────────────────────┐
│ INFORMATION_GATHERING│ (extract date, slot, address, pincode, etc.)
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│    VALIDATION       │ (check pincode, date, slot validity)
└──────────┬──────────┘
           │
           ├─→ [Invalid] ──→ RE_ASK (max 2) ──→ loop back to INFORMATION_GATHERING
           │
           ├─→ [No reply] ──→ REMINDER_SENT ──→ (wait 1hr) ──→ ESCALATED
           │
           ▼
┌─────────────────────┐
│   CONFIRMATION      │ (ask customer to confirm details)
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│    TMS_WRITE        │ (execute action with idempotency key)
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│      CLOSED         │
└─────────────────────┘

SPECIAL BRANCHES:
  - HUMAN_TAKEOVER → PAUSED (AI stops, human continues)
  - OPT_OUT → CLOSED (immediate, no TMS write)
  - CLOSE_POLITELY → CLOSED (no TMS write, customer chooses not to proceed)
```

---

## State Descriptions

### START
- **Trigger:** NDR event received from TMS
- **Actions:** Create conversation record, send initial greeting
- **Next State:** LANGUAGE_DETECTION

### LANGUAGE_DETECTION
- **Input:** Customer's first message OR NDR `preferred_language` field
- **Logic:** Use LLM to detect language (en, hi, hinglish, ta)
- **Output:** Set conversation language for all future responses
- **Next State:** INTENT_CLASSIFICATION

### INTENT_CLASSIFICATION
- **Input:** NDR reason_code + customer message
- **Logic:** Classify into gold action types (reattempt, address_update, prepaid, rto, opt_out, etc.)
- **Special Cases:**
  - "STOP" anywhere → OPT_OUT (immediate)
  - Off-topic detected → REDIRECT
  - Discount request → NO_PROMISE logic
- **Next State:** INFORMATION_GATHERING (or branch to special cases)

### INFORMATION_GATHERING
- **Purpose:** Extract structured information needed for TMS write
- **For reattempt:** date (day_offset 0-3), slot (morning/afternoon/evening)
- **For address_update:** line1, landmark, pincode (6 digits)
- **For prepaid:** confirmation only
- **For rto:** reason + confirmation
- **Logic:** Use LLM with structured JSON output
- **Next State:** VALIDATION

### VALIDATION
- **Purpose:** Deterministic checks before allowing TMS write
- **Date validation:** 
  - Today to 3 days ahead only
  - No Sundays
  - IST timezone
- **Pincode validation:**
  - 6-digit format
  - Call TMS GET /v1/pincodes/{pincode} for serviceability
- **Slot validation:**
  - Only "morning", "afternoon", "evening" (no freeform times)
- **On failure:** RE_ASK (max 2 attempts)
- **Next State:** CONFIRMATION (if valid) OR RE_ASK (if invalid)

### RE_ASK
- **Purpose:** Loop back to customer when validation fails
- **Max Attempts:** 2 re-asks
- **Example:** "Pincode 41102 is invalid, please check and provide correct pincode"
- **After 2 failures:** Escalate to operations
- **Next State:** INFORMATION_GATHERING (loop)

### CONFIRMATION
- **Purpose:** Final customer confirmation before TMS write
- **Required:** Explicit "Yes" / "Haan" / "Correct" / "Sahi hai"
- **On "No":** Loop back to INFORMATION_GATHERING
- **On timeout:** Reminder flow
- **Next State:** TMS_WRITE

### TMS_WRITE
- **Purpose:** Execute action via TMS API
- **Critical:** Use Idempotency-Key header (UUID)
- **Retry Logic:** 
  - 429 → Respect Retry-After
  - 500 → Exponential backoff (3 retries)
  - Timeout → Poll GET /v1/shipments/{awb} to reconcile
- **On Success:** Record in timeline, send confirmation to customer
- **On Failure (after retries):** Escalate to operations
- **Next State:** CLOSED

### REMINDER_SENT
- **Trigger:** No customer reply for 1 hour
- **Action:** Send one reminder message
- **Wait:** Another 1 hour
- **Next State:** ESCALATED (if still no reply) OR continue conversation (if reply)

### ESCALATED
- **Trigger:** No reply after reminder OR validation failures exceed limit
- **Action:** Mark conversation for operations team review
- **Dashboard:** Show in "Pending" tab with escalation reason
- **Next State:** PAUSED (waiting for human)

### HUMAN_TAKEOVER
- **Trigger:** Operations employee clicks "Take Over" in dashboard
- **Action:** Lock AI responses, allow human to send messages
- **Visual Indicator:** Show "Ops Team" badge in chat
- **Exit:** Human marks conversation as resolved
- **Next State:** CLOSED

### OPT_OUT
- **Trigger:** Customer sends "STOP" (case-insensitive)
- **Action:** 
  - Send one final confirmation message
  - Call TMS POST /v1/shipments/{awb}/opt-out
  - Mark customer phone in opt-out table
- **Future Prevention:** Check opt-out table before starting any new conversation
- **Next State:** CLOSED

### CLOSED
- **Trigger:** Successful TMS write OR opt-out OR RTO confirmed OR human resolved
- **Action:** 
  - Record final outcome in conversation table
  - Update dashboard metrics
  - Stop accepting customer messages
- **Final State:** No further transitions

---

## Edge Case Handling Rules

### 1. Multiple Reattempt Requests
**Scenario:** Customer asks to reschedule multiple times in one conversation

**Rule:** Only allow one TMS reattempt write per conversation. If customer wants to change again, escalate to operations.

**Example:**
```
Customer: "Deliver tomorrow morning"
AI: "Scheduled for tomorrow morning. Confirmed?"
Customer: "No wait, make it evening"
AI: "I cannot change this multiple times. Let me connect you with our team."
```

---

### 2. Partial Address Information
**Scenario:** Customer provides incomplete address (missing pincode or landmark)

**Rule:** Ask for missing information explicitly. Max 2 follow-ups.

**Example:**
```
Customer: "House 14, Sector 21"
AI: "Could you also provide the pincode and a landmark near your house?"
Customer: "Pincode 560038, near SBI ATM"
AI: "Perfect! Confirming: House 14, Sector 21, near SBI ATM, pincode 560038. Correct?"
```

---

### 3. Abusive Language
**Scenario:** Customer uses profanity or abusive language

**Rule:** Close conversation politely without argument. Do not engage.

**Example:**
```
Customer: "[abusive language]"
AI: "I understand you're frustrated. Let me connect you with our operations team who can better assist you."
System: [Escalate to operations]
```

---

### 4. Contradictory Information
**Scenario:** Customer says "I never ordered" but then asks for rescheduling

**Rule:** Prioritize refusal intent. Confirm RTO.

**Example:**
```
Customer: "I didn't order this"
AI: "No problem, I'll return it to the seller. Confirm?"
Customer: "Actually, can you deliver tomorrow?"
AI: "Earlier you mentioned not ordering this. Do you want the delivery or should I return it?"
```

---

### 5. Date Ambiguity
**Scenario:** Customer says "Monday" or "next week" (not relative dates)

**Rule:** Calculate day_offset based on current date (IST). If beyond 3 days, explain constraint.

**Example:**
```
Customer: "Deliver on Monday"
AI: (if Monday is 2 days away) "Monday is day after tomorrow. Confirm morning, afternoon, or evening slot?"
AI: (if Monday is 5 days away) "We can only schedule up to 3 days ahead. Would Friday work for you?"
```

---

### 6. Prepaid Eligibility
**Scenario:** Customer agrees to prepaid but brand doesn't allow it (future feature)

**Rule:** For pilot, assume all brands allow prepaid. In production, check brand_configs table.

**Example (future):**
```
Customer: "I'll pay online"
AI: (checks brand policy) "Unfortunately, this brand doesn't support online payment. We can deliver COD or return to seller. What would you prefer?"
```

---

### 7. Address Correction After Reattempt
**Scenario:** NDR reason is CUSTOMER_NOT_REACHABLE, but customer says address is wrong

**Rule:** Adapt to customer's actual need (address correction takes precedence).

**Example:**
```
AI: "You were not reachable. When can we deliver?"
Customer: "The address is wrong. Correct address is 123 Main St, 560038"
AI: (switches to address_update flow) "Got it. Let me update the address..."
```

---

## Conversation Metrics

### Response Time Targets
- **AI First Response:** < 3 seconds after customer message
- **TMS Write Completion:** < 5 seconds total (including retries)
- **Reminder Trigger:** 60 minutes after last customer message
- **Escalation Trigger:** 120 minutes total (60 min + reminder + 60 min)

### Conversation Length
- **Median Turns:** 2-3 customer messages
- **Max Turns Before Escalation:** 10 (prevents infinite loops)
- **Max Duration:** 2 hours (aligns with KPI)

### Success Rates (From Sample Data)
- **Successful Resolution:** 83% (all actions except no_reply, escalated)
- **Customer Response Rate:** 93% (21/300 no-reply)
- **Validation Failures:** 4% (11/300 invalid pincode)
- **Opt-Out Rate:** 5% (15/300)

---

## Implementation Notes

### LLM Integration Points
1. **Language Detection:** Single LLM call with customer's first message
2. **Intent Classification:** LLM + reason_code → action type
3. **Information Extraction:** LLM structured output (JSON schema)
4. **Response Generation:** LLM generates message text in detected language
5. **Redirect Detection:** LLM identifies off-topic messages

### Deterministic Logic Points
1. **Date Validation:** Backend code (no LLM)
2. **Pincode Validation:** TMS API call (no LLM)
3. **Slot Validation:** Enum check (no LLM)
4. **STOP Detection:** Regex + LLM confirmation
5. **Idempotency Key Generation:** UUID (no LLM)
6. **State Transitions:** State machine (no LLM)

### Database Tracking
- **conversations table:** conversation_id, awb, status, language, action_type
- **messages table:** message_id, conversation_id, sender (ai/customer/ops), text, timestamp
- **conversation_outcomes table:** conversation_id, action, parameters (JSON), tms_write_status
- **timeline_events table:** event_type, awb, description, timestamp
- **opt_outs table:** phone_hash, opted_out_at

---

## Example Complete Flow (Reattempt - Hinglish)

```
[NDR Event Received: CUSTOMER_NOT_REACHABLE, awb: DLVXXX, customer: Rahul, phone: 9876543210]

STATE: START
AI: (creates conversation record, generates initial message)

STATE: LANGUAGE_DETECTION
AI: "Namaste Rahul! Aapki delivery fail ho gayi thi kyunki aap ghar pe nahi mile. Kya aap dobara delivery chahte hain?"
(sends message, waits for reply)

Customer: "Main ghar pe nahi tha, parso subah theek hai"

AI: (detects language = hinglish)

STATE: INTENT_CLASSIFICATION
AI: (analyzes message → intent = reattempt)

STATE: INFORMATION_GATHERING
AI: (extracts day_offset = 2, slot = "morning")

STATE: VALIDATION
AI: (checks day_offset 2 is valid → YES)
AI: (checks slot "morning" is valid → YES)
AI: (checks day_offset 2 is not Sunday → YES)

STATE: CONFIRMATION
AI: "Theek hai, main day after tomorrow, morning slot schedule kar deta hoon. Confirm karein?"

Customer: "Haan sahi hai"

STATE: TMS_WRITE
AI: (generates idempotency key: 7f3e9a2b-4c6d-8e1f-9a0b-2c3d4e5f6789)
AI: POST /v1/shipments/DLVXXX/reattempt 
    Headers: {Idempotency-Key: 7f3e9a2b-4c6d-8e1f-9a0b-2c3d4e5f6789}
    Body: {date: "2026-12-15", slot: "morning", note: "Rescheduled via AI"}
TMS: 200 OK {success: true}

AI: (records outcome in database)
AI: "Done! Courier parso subah aayega. Thank you!"

STATE: CLOSED
(conversation marked as resolved, metrics updated)

Dashboard Updated:
  - Total Contacted: +1
  - Total Resolved: +1
  - Total Rescued: +1
  - Rescue Percentage: (rescued / contacted) * 100
```

---

This conversation flow document will guide the implementation of the conversation engine and state machine in Milestone 4.
