# Dataset Analysis Summary

## Overview

**NDR Events:** 2,000 shipments with failed delivery attempts
**Sample Conversations:** 300 annotated customer interactions with gold-standard outcomes
**Purpose:** Training data for AI agent evaluation and testing

## NDR Events Distribution (2,000 events)

### Reason Codes
| Reason Code | Count | Percentage |
|------------|-------|------------|
| CUSTOMER_NOT_REACHABLE | 757 | 37.9% |
| ADDRESS_ISSUE | 462 | 23.1% |
| FUTURE_DELIVERY_REQUESTED | 270 | 13.5% |
| CUSTOMER_REFUSED | 266 | 13.3% |
| COD_NOT_READY | 245 | 12.3% |

**Key Insight:** Nearly 38% of NDRs are due to customer not being reachable, requiring proactive re-engagement and rescheduling.

### Payment Mode
- **COD:** 100% (2,000 events)
- All failed deliveries in the dataset are Cash-on-Delivery orders

### Brand Distribution
| Brand | Count |
|-------|-------|
| The Souled Store | 232 |
| Bombay Shaving Co | 215 |
| Lenskart Lite | 201 |
| boAt | 201 |
| Sugar Cosmetics | 200 |
| Snitch | 199 |
| Wakefit | 198 |
| Bewakoof | 196 |
| Plum | 194 |
| Mamaearth | 164 |

**Key Insight:** Dataset represents 10 major D2C brands across fashion, cosmetics, lifestyle, and home categories.

## Sample Conversations Analysis (300 conversations)

### Language Distribution
| Language | Count | Percentage |
|----------|-------|------------|
| English (en) | 94 | 31.3% |
| Hinglish | 88 | 29.3% |
| Hindi (hi) | 69 | 23.0% |
| Tamil (ta) | 49 | 16.3% |

**Key Insight:** Nearly 70% of customers communicate in Indian languages or Hinglish. Robust multilingual support is critical, with special attention to Roman-script Hindi (Hinglish).

### Gold Action Distribution
| Action | Count | Percentage | Description |
|--------|-------|------------|-------------|
| reattempt | 97 | 32.3% | Schedule new delivery date/slot |
| address_update | 55 | 18.3% | Correct delivery address |
| prepaid | 31 | 10.3% | Convert COD to prepaid |
| rto | 26 | 8.7% | Confirm return to origin |
| no_reply | 21 | 7.0% | Customer never responds |
| close_politely | 20 | 6.7% | End conversation without action |
| redirect | 18 | 6.0% | Steer off-topic back to delivery |
| no_promise | 17 | 5.7% | Refuse unauthorized discounts |
| opt_out | 15 | 5.0% | STOP request enforcement |

**Key Insights:**
1. **Top 3 actions** (reattempt, address_update, prepaid) cover 61% of scenarios
2. **Edge cases** (redirect, no_promise, opt_out) represent 17% and require strict guardrails
3. **No-reply scenarios** (7%) require automated reminder + escalation logic
4. **9 distinct actions** must be correctly classified and executed

### Conversation Complexity

**Simple Conversations (1-2 customer turns):**
- Majority of conversations require 1-2 customer messages to resolve
- Example: "Deliver tomorrow evening" → Confirm → Done

**Complex Conversations (3+ turns):**
- Address corrections with invalid pincodes (11 cases identified)
- Multi-step information gathering (landmark, house number, pincode)
- Language detection and switching mid-conversation

**No-Reply Conversations:**
- 21 conversations (7%) where customer never responds
- Gold standard: Send one reminder, then escalate to operations
- Must not spam customers

**Adversarial Cases:**
- Off-topic questions (cricket scores, product recommendations)
- Discount requests (must refuse without promising)
- Abusive language (must close politely)
- STOP requests (must comply immediately)

### Invalid Pincode Scenarios (11 cases)

**Pattern:** Customer provides wrong pincode format, corrects after validation error

**Examples:**
- 41102 → 411021 (missing digit)
- 11001 → 110016 (wrong code)
- 64101 → 641012 (typo)

**Required Logic:**
1. Extract pincode from customer message
2. Validate via TMS /v1/pincodes/{pincode} endpoint
3. If invalid, ask customer to re-confirm
4. Only update TMS after successful validation

## Critical Requirements Derived from Dataset

### 1. Multilingual NLU
- Must detect language from first customer message
- Support code-mixing (Hinglish) and Roman script
- Respond in customer's detected language
- Handle Tamil script (16% of conversations)

### 2. Intent Classification (9 classes)
AI must distinguish between:
- Rescheduling intent vs. address correction
- Genuine refusal vs. negotiation attempt
- STOP request vs. casual "stop" in sentence
- Off-topic vs. delivery-related questions

### 3. Information Extraction
Structured extraction required for:
- **Dates:** "parso", "day after tomorrow", "tomorrow" → day_offset (0-3)
- **Time Slots:** "subah", "morning", "shaam", "evening" → slot enum
- **Addresses:** Line1, landmark, pincode (6-digit validation)
- **Confirmation:** "haan", "yes", "sahi hai", "correct" → boolean

### 4. Validation Rules (Deterministic Logic)
- **Date:** today to 3 days ahead, no Sundays (IST timezone)
- **Pincode:** 6 digits, TMS serviceability check
- **Slot:** Only morning, afternoon, evening (no freeform times)
- **Confirmation:** Must get explicit customer confirmation before TMS write

### 5. Edge Case Handling
- **No-reply:** One reminder after 24 hours, then escalate
- **Off-topic:** Politely redirect to delivery topic (max 2 redirects)
- **Discount requests:** Never promise, explain options available
- **STOP:** Immediate opt-out, no further messages
- **Abusive language:** Close politely, no argument

### 6. Conversation State Machine
Based on gold actions, conversations follow state transitions:
```
START → Language Detection → Intent Classification → Information Gathering → Validation → Confirmation → TMS Write → CLOSED
```

**Branch states:**
- NO_REPLY → Reminder Sent → (Wait) → Escalated
- OPT_OUT → Immediate closure
- REDIRECT → Return to Intent Classification (max 2 times)
- VALIDATION_FAILED → Return to Information Gathering

## Evaluation Harness Requirements

The 300 sample conversations provide gold-standard outcomes for automated evaluation:

**Metrics to Measure:**
1. **Action Accuracy:** Predicted action matches gold action (target: >90%)
2. **Information Extraction Accuracy:** 
   - Date/slot extraction for reattempt
   - Address components for address_update
   - Pincode validation for invalid cases
3. **Language Detection Accuracy:** Predicted language matches gold language
4. **Edge Case Compliance:**
   - Zero false promises on no_promise cases
   - 100% opt-out compliance on STOP requests
   - Proper redirect behavior on off-topic messages
5. **Conversation Closure:** Appropriate closure for no-reply cases

**Test Methodology:**
1. Replay each conversation's customer_turns through the AI agent
2. Compare final extracted action and parameters with gold standard
3. Flag failures for manual review and prompt tuning
4. Do NOT hardcode answers for specific conversation IDs

## Ambiguities and Gaps

### 1. Customer Chat Access Mechanism
Dataset does not specify how customers access the chat interface (SMS link, QR code, direct URL). This affects customer onboarding flow.

### 2. Conversation Timeout
Gold standard includes "no_reply" cases but doesn't specify timeout duration before escalation.

### 3. Human Takeover Mid-Conversation
No sample conversations show human takeover scenarios. Need to design state lock mechanism independently.

### 4. Brand-Specific Policies
Dataset doesn't indicate if different brands have different prepaid conversion eligibility. Assuming uniform policy for pilot.

### 5. Reminder Timing
"One reminder" mentioned but timing not specified (immediate? after 1 hour? after 24 hours?).

### 6. City Field Empty
All 2,000 NDR events have empty city field in analysis, but sample conversations reference cities. Need to verify TMS response format.

## Recommendations for Implementation

1. **Start with High-Frequency Actions:** Focus on reattempt (32%), address_update (18%), prepaid (10%) in initial development

2. **Build Robust Validation Layer:** Deterministic pincode, date, and slot validation before any LLM-based extraction

3. **Multilingual Testing:** Ensure test coverage across all 4 languages in evaluation harness

4. **Edge Case Guardrails:** Implement strict rules for no_promise and opt_out before general availability

5. **Idempotency from Day 1:** Given TMS unreliability, build idempotent writes into initial architecture (not retrofit)

6. **State Machine Design:** Implement explicit conversation state machine rather than purely generative approach

7. **Evaluation-Driven Development:** Run evaluation harness after each prompt/logic change to catch regressions

8. **PII Masking Early:** Implement PII masking layer before first LLM integration to establish security baseline
