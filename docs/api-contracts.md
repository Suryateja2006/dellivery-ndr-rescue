# API Contracts (CORRECTED)

## Overview

Complete HTTP REST and WebSocket API specification for the Dellivery NDR Rescue platform.

**Endpoints:**
- **11 REST Endpoints** (9 production + 2 evaluation)
- **1 WebSocket Endpoint**
- **7 WebSocket Events** (2 client→server, 5 server→client)

**Base URL:** `http://localhost:8000` (development)

---

## Authentication & Authorization

### Operations Dashboard

**Method:** Bearer token authentication

```
Authorization: Bearer <OPS_API_KEY>
```

**Applies to:**
- All `/api/dashboard/*` endpoints
- All `/api/ndr/*` endpoints (ops viewing)
- Conversation takeover/release endpoints

**Key Storage:** Environment variable `OPS_API_KEY`

---

### Customer Chat

**Pilot:** ⚠️ **UNAUTHENTICATED** - Demo only

- POST /api/conversations - Anyone with AWB can start conversation
- GET /api/conversations/:id - Anyone with conversation_id can retrieve
- WS /ws/chat/:conversation_id - Anyone can connect

**Security:** Relies on UUID secrecy (conversation_id is non-guessable)

**Production:** Would require phone verification (SMS OTP) before access

**Documented as:** "Pilot accepts unauthenticated AWB access for internal testing. Production requires customer phone verification."

---

### Webhooks

**Pilot:** ⚠️ **NO SIGNATURE VERIFICATION**

- POST /webhooks/ndr - Accepts unsigned webhooks
- Mitigation: IP whitelist (TMS server IPs only)

**Production:** Implement HMAC signature verification if TMS supports it

**Action Item:** Ask TMS team (Karan) if webhook signing available

---

### Evaluation Endpoints

**Enabled only when:** `ENABLE_EVAL_ENDPOINTS=true` in environment

**Authentication:** None (internal testing only)

**Production:** Must be disabled (`ENABLE_EVAL_ENDPOINTS=false`)

---

## REST API Endpoints

### 1. POST /api/conversations

**Purpose:** Start new conversation for an AWB

**Auth:** None (pilot) / Customer phone OTP (production)

**Request:**
```json
{
  "awb": "DLVXXX"
}
```

**Response (200 OK):**
```json
{
  "conversation_id": "550e8400-e29b-41d4-a716-446655440000",
  "ndr_id": "NDR123",
  "awb": "DLVXXX",
  "status": "active",
  "language": null,
  "messages": [
    {
      "id": "msg-uuid",
      "sender": "ai",
      "text": "Namaste! Aapki delivery fail ho gayi thi...",
      "created_at": "2024-12-15T10:30:00+05:30"
    }
  ],
  "ndr_event": {
    "ndr_id": "NDR123",
    "reason_code": "CUSTOMER_NOT_REACHABLE",
    "attempt_no": 2,
    "attempted_at": "2024-12-15T09:00:00+05:30"
  },
  "shipment": {
    "awb": "DLVXXX",
    "brand": "Bewakoof",
    "payment_mode": "COD",
    "cod_amount": "999.00",
    "address_city": "Mumbai",
    "address_pincode": "400012"
  }
}
```

**Error Responses:**
```json
// 404 Not Found - AWB not found in system
{
  "detail": "No NDR event found for AWB: DLVXXX"
}

// 409 Conflict - Conversation already exists for this NDR
{
  "detail": "Conversation already exists for NDR: NDR123"
}

// 403 Forbidden - Customer opted out
{
  "detail": "Customer has opted out of messaging"
}
```

**Notes:**
- Returns conversation for **most recent NDR event** for the AWB
- Timestamps in IST (UTC+5:30)
- PII decrypted in response (customer_name, address_city)
- `cod_amount` as string (decimal) to preserve precision

---

### 2. GET /api/conversations/:id

**Purpose:** Get conversation details with all messages

**Auth:** None (pilot) / Customer phone OTP or ops token (production)

**Response (200 OK):**
```json
{
  "conversation_id": "550e8400-e29b-41d4-a716-446655440000",
  "ndr_id": "NDR123",
  "awb": "DLVXXX",
  "status": "active",
  "language": "hinglish",
  "current_intent": "reattempt",
  "reminder_sent_at": null,
  "escalated_at": null,
  "taken_over_by": null,
  "created_at": "2024-12-15T10:30:00+05:30",
  "updated_at": "2024-12-15T10:35:00+05:30",
  "messages": [
    {
      "id": "msg-1",
      "sender": "ai",
      "text": "Namaste! Aapki delivery fail ho gayi thi...",
      "is_internal": false,
      "created_at": "2024-12-15T10:30:00+05:30"
    },
    {
      "id": "msg-2",
      "sender": "customer",
      "text": "Parso subah theek hai",
      "is_internal": false,
      "created_at": "2024-12-15T10:32:00+05:30"
    }
  ],
  "outcome": {
    "action": "reattempt",
    "parameters": {
      "date": "2024-12-17",
      "slot": "morning"
    },
    "tms_status": "success",
    "completed_at": "2024-12-15T10:35:00+05:30"
  },
  "ndr_event": {
    "ndr_id": "NDR123",
    "reason_code": "CUSTOMER_NOT_REACHABLE",
    "attempt_no": 2,
    "attempted_at": "2024-12-15T09:00:00+05:30"
  },
  "shipment": {
    "awb": "DLVXXX",
    "brand": "Bewakoof",
    "payment_mode": "COD",
    "cod_amount": "999.00",
    "customer_name": "Rahul",
    "address_line1": "123 Main St",
    "address_city": "Mumbai",
    "address_pincode": "400012"
  }
}
```

**Error Responses:**
```json
// 404 Not Found
{
  "detail": "Conversation not found"
}
```

**Notes:**
- Messages decrypted before response
- PII included (name, address) - authorized access
- `tms_status`: "pending", "in_progress", "success", "timeout", "failed", "unknown"
- If `tms_status=timeout` or `unknown`, show "Processing, please wait" in UI

---

### 3. POST /api/conversations/:id/takeover

**Purpose:** Operator takes over conversation from AI

**Auth:** `Authorization: Bearer <OPS_API_KEY>`

**Request:**
```json
{
  "operator_email": "ops@dellivery.com"
}
```

**Response (200 OK):**
```json
{
  "success": true,
  "conversation_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "human_takeover",
  "taken_over_by": "ops@dellivery.com",
  "taken_over_at": "2024-12-15T11:00:00+05:30"
}
```

**Error Responses:**
```json
// 403 Forbidden - Already taken over by another operator
{
  "detail": "Conversation already taken over by another operator"
}

// 400 Bad Request - Conversation closed
{
  "detail": "Cannot take over a closed conversation"
}

// 401 Unauthorized - Invalid/missing ops token
{
  "detail": "Invalid or missing authorization token"
}
```

---

### 4. POST /api/conversations/:id/release

**Purpose:** Operator releases conversation back to AI

**Auth:** `Authorization: Bearer <OPS_API_KEY>`

**Response (200 OK):**
```json
{
  "success": true,
  "conversation_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "active"
}
```

**Error Responses:**
```json
// 400 Bad Request - Not currently taken over
{
  "detail": "Conversation is not under human takeover"
}
```

---

### 5. GET /api/ndr

**Purpose:** List NDR shipments with filters and pagination (ops dashboard)

**Auth:** `Authorization: Bearer <OPS_API_KEY>`

**Query Parameters:**
- `status` (optional): `open` (has conversation) or `closed` (resolved)
- `reason_code` (optional): Filter by NDR reason code
- `brand` (optional): Filter by brand
- `language` (optional): Filter by detected conversation language
- `awb` (optional): Search by specific AWB
- `date_from` (optional): ISO 8601 date (IST assumed)
- `date_to` (optional): ISO 8601 date (IST assumed)
- `page` (default: 1): Page number
- `per_page` (default: 50, max: 100): Items per page

**Example:**
```
GET /api/ndr?status=open&reason_code=CUSTOMER_NOT_REACHABLE&date_from=2024-12-15&page=1&per_page=20
```

**Response (200 OK):**
```json
{
  "data": [
    {
      "awb": "DLVXXX",
      "ndr_id": "NDR123",
      "reason_code": "CUSTOMER_NOT_REACHABLE",
      "brand": "Bewakoof",
      "attempted_at": "2024-12-15T09:00:00+05:30",
      "conversation": {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "status": "active",
        "language": "hinglish",
        "created_at": "2024-12-15T10:30:00+05:30"
      }
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 150,
    "total_pages": 8
  }
}
```

---

### 6. GET /api/ndr/:awb

**Purpose:** Get single shipment details with all NDR events (ops dashboard)

**Auth:** `Authorization: Bearer <OPS_API_KEY>`

**Response (200 OK):**
```json
{
  "shipment": {
    "awb": "DLVXXX",
    "brand": "Bewakoof",
    "payment_mode": "COD",
    "cod_amount": "999.00",
    "customer_name": "Rahul",
    "customer_phone": "9876543210",
    "address_line1": "123 Main St",
    "address_city": "Mumbai",
    "address_pincode": "400012",
    "items": [
      {"sku": "SKU123", "name": "T-shirt", "qty": 1}
    ]
  },
  "ndr_events": [
    {
      "ndr_id": "NDR123",
      "reason_code": "CUSTOMER_NOT_REACHABLE",
      "courier_remark": "Phone switched off",
      "attempt_no": 2,
      "attempted_at": "2024-12-15T09:00:00+05:30",
      "conversation": {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "status": "active",
        "message_count": 3
      }
    }
  ]
}
```

**Notes:**
- Shows ALL NDR events for the AWB (1:N relationship)
- PII decrypted (ops authorized access)
- Phone number visible to ops

---

### 7. GET /api/dashboard/metrics

**Purpose:** Get dashboard KPIs

**Auth:** `Authorization: Bearer <OPS_API_KEY>`

**Query Parameters:**
- `period` (optional): `today` (default), `week`, `month`
- `date` (optional): Specific date in ISO 8601 (IST assumed)

**Response (200 OK):**
```json
{
  "period": "today",
  "date": "2024-12-15",
  "timezone": "Asia/Kolkata",
  "metrics": {
    "total_contacted": 150,
    "total_resolved": 120,
    "total_rescued": 95,
    "rescue_percentage": 63.3,
    "pending_conversations": 15,
    "escalated_conversations": 10,
    "avg_resolution_time_minutes": 45,
    "median_resolution_time_minutes": 30
  },
  "by_action": {
    "reattempt": 50,
    "address_update": 25,
    "prepaid": 15,
    "rto": 20,
    "opt_out": 5,
    "no_reply": 5
  },
  "by_language": {
    "hinglish": 60,
    "en": 50,
    "hi": 30,
    "ta": 10
  }
}
```

**Notes:**
- Timestamps aggregated by IST date boundaries (00:00 to 23:59 IST)
- `total_rescued` = count of outcomes with `tms_status=success` and `action` in `['reattempt', 'address_update', 'prepaid']`
- Resolution time = `conversation.created_at` to `outcome.completed_at`

---

### 8. GET /api/dashboard/timeline/:awb

**Purpose:** Get complete shipment timeline (all events)

**Auth:** `Authorization: Bearer <OPS_API_KEY>`

**Response (200 OK):**
```json
{
  "awb": "DLVXXX",
  "events": [
    {
      "id": "event-1",
      "event_type": "ndr_received",
      "description": "NDR received from TMS: CUSTOMER_NOT_REACHABLE",
      "actor": "system",
      "created_at": "2024-12-15T09:00:00+05:30"
    },
    {
      "id": "event-2",
      "event_type": "conversation_started",
      "description": "AI conversation started",
      "actor": "ai",
      "created_at": "2024-12-15T09:05:00+05:30"
    },
    {
      "id": "event-3",
      "event_type": "customer_message",
      "description": "Customer replied: 'Parso subah theek hai'",
      "actor": "customer",
      "created_at": "2024-12-15T09:10:00+05:30"
    },
    {
      "id": "event-4",
      "event_type": "tms_write",
      "description": "Reattempt scheduled for 2024-12-17 morning slot",
      "actor": "ai",
      "created_at": "2024-12-15T09:12:00+05:30"
    }
  ]
}
```

**Notes:**
- Descriptions decrypted before response (may contain customer names)
- Chronological order (oldest to newest)
- Covers all NDR events for the AWB

---

### 9. POST /webhooks/ndr

**Purpose:** Receive TMS webhook notifications

**Auth:** ⚠️ None (pilot - IP whitelist only)

**Request (from TMS):**
```json
{
  "ndr_id": "NDR123",
  "awb": "DLVXXX",
  "reason_code": "CUSTOMER_NOT_REACHABLE",
  "courier_remark": "Phone switched off",
  "attempt_no": 2,
  "attempted_at": "2024-12-15T09:00:00Z",
  "payment_mode": "COD",
  "cod_amount": 999,
  "customer": {
    "name": "Rahul",
    "phone": "9876543210",
    "preferred_language": null
  },
  "address": {
    "line1": "123 Main St",
    "city": "Mumbai",
    "pincode": "400012"
  },
  "items": [
    {"sku": "SKU123", "name": "T-shirt", "qty": 1}
  ]
}
```

**Response (200 OK):**
```json
{
  "status": "success",
  "ndr_id": "NDR123",
  "conversation_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Response (200 OK - already processed):**
```json
{
  "status": "already_processed",
  "ndr_id": "NDR123"
}
```

**Notes:**
- Race-safe: `INSERT ... ON CONFLICT DO NOTHING` on `processed_ndrs.ndr_id`
- If duplicate (from polling), returns `already_processed` without error
- Production: Add HMAC signature verification

---

### 10. POST /api/eval/conversations

**Purpose:** Start conversation for evaluation (bypasses opt-out checks)

**Auth:** None (internal testing only)

**Enabled:** Only when `ENABLE_EVAL_ENDPOINTS=true`

**Request:**
```json
{
  "awb": "DLVXXX"
}
```

**Response (200 OK):**
```json
{
  "conversation_id": "550e8400-e29b-41d4-a716-446655440000",
  "messages": [
    {
      "text": "Namaste! Aapki delivery fail ho gayi thi..."
    }
  ]
}
```

**Notes:**
- Fetches NDR from TMS using server-side credentials (not caller-supplied)
- Bypasses opt-out check (for testing purposes)
- Must be disabled in production

---

### 11. POST /api/eval/conversations/:id/messages

**Purpose:** Send customer message and get AI response (synchronous for eval)

**Auth:** None (internal testing only)

**Enabled:** Only when `ENABLE_EVAL_ENDPOINTS=true`

**Request:**
```json
{
  "text": "Parso subah theek hai"
}
```

**Response (200 OK):**
```json
{
  "messages": [
    {
      "text": "Theek hai, main day after tomorrow, morning slot schedule kar deta hoon. Confirm karein?"
    }
  ]
}
```

**Response (200 OK - conversation closed after confirmation):**
```json
{
  "messages": [
    {
      "text": "Done! Courier parso subah aayega. Thank you!"
    }
  ],
  "outcome": {
    "action": "reattempt",
    "parameters": {
      "date": "2024-12-17",
      "slot": "morning"
    },
    "tms_status": "success"
  }
}
```

---

## WebSocket API

### WS /ws/chat/:conversation_id

**Purpose:** Bidirectional real-time messaging

**Auth:** ⚠️ None (pilot - UUID-based access control)

**Connection:**
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/chat/550e8400-e29b-41d4-a716-446655440000');
```

**Production:** Add JWT verification before accepting WebSocket connection

---

### Client → Server Events

#### 1. customer_message

Send customer message

```json
{
  "type": "customer_message",
  "text": "Parso subah theek hai"
}
```

#### 2. typing (optional)

Typing indicator

```json
{
  "type": "typing",
  "is_typing": true
}
```

---

### Server → Client Events

#### 1. ai_message

AI response

```json
{
  "type": "ai_message",
  "message": {
    "id": "msg-uuid",
    "sender": "ai",
    "text": "Theek hai, main day after tomorrow...",
    "created_at": "2024-12-15T10:35:00+05:30"
  }
}
```

#### 2. operator_message

Human operator message (after takeover)

```json
{
  "type": "operator_message",
  "message": {
    "id": "msg-uuid",
    "sender": "operator",
    "text": "Hi! I'm from Dellivery support. How can I help?",
    "created_at": "2024-12-15T11:00:00+05:30"
  }
}
```

#### 3. status_update

Conversation status changed

```json
{
  "type": "status_update",
  "status": "human_takeover",
  "taken_over_by": "Support Team",
  "message": "An operator has joined the conversation"
}
```

**Possible statuses:** `active`, `waiting_for_reply`, `reminder_sent`, `human_takeover`, `escalated`, `closed`

#### 4. conversation_closed

Conversation ended

```json
{
  "type": "conversation_closed",
  "outcome": {
    "action": "reattempt",
    "parameters": {
      "date": "2024-12-17",
      "slot": "morning"
    },
    "tms_status": "success",
    "message": "Done! Courier parso subah aayega. Thank you!"
  }
}
```

**If TMS timeout:**
```json
{
  "type": "conversation_closed",
  "outcome": {
    "action": "reattempt",
    "tms_status": "timeout",
    "message": "Processing your request, please wait..."
  }
}
```

#### 5. error

Error occurred

```json
{
  "type": "error",
  "error": "Invalid message format",
  "code": "VALIDATION_ERROR"
}
```

**Error codes:**
- `VALIDATION_ERROR` - Invalid message format
- `CONVERSATION_CLOSED` - Cannot send to closed conversation
- `RATE_LIMIT_EXCEEDED` - Too many messages
- `SERVER_ERROR` - Internal error

---

## Error Response Format

**Standard:**
```json
{
  "detail": "Human-readable error message",
  "code": "ERROR_CODE",
  "field": "field_name"  // Optional, for validation errors
}
```

**HTTP Status Codes:**
- `200 OK` - Success
- `400 Bad Request` - Invalid request (validation error)
- `401 Unauthorized` - Missing/invalid API key
- `403 Forbidden` - Operation not allowed (opted out, already taken over)
- `404 Not Found` - Resource not found
- `409 Conflict` - Resource already exists
- `429 Too Many Requests` - Rate limit exceeded
- `500 Internal Server Error` - Server error
- `503 Service Unavailable` - TMS API unavailable

---

## Rate Limiting

**Customer Chat:**
- 100 requests per minute per IP
- WebSocket: 20 messages per minute per connection

**Operations Dashboard:**
- 1000 requests per minute per API key

**TMS API (Internal):**
- 30 requests per minute (global rate limiter)

---

## PII in API Responses

**Operations Dashboard (authorized):**
- ✅ Customer name
- ✅ Customer phone
- ✅ Full address
- ✅ Message text (decrypted)

**Customer Chat (unauthenticated in pilot):**
- ✅ Own name
- ✅ Own address
- ✅ Own messages
- ❌ Other customers' data
- ❌ Operator email/name

**Logs:**
- ❌ Never log plaintext PII
- ✅ Use encrypted description in logs
- ✅ Use phone_lookup hash (not phone number)

---

## OpenAPI Documentation

**Auto-generated:**
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

---

## Next Steps

1. Implement FastAPI routers with Pydantic schemas
2. Add authentication/authorization middleware
3. Implement PII decryption in service layer (not models)
4. Write integration tests for all endpoints
5. Document timeout/unknown TMS write handling in UI
