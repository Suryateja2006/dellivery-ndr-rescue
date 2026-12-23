# System Architecture

## Overview

Dellivery NDR Rescue is a **modular monolith** built with Python FastAPI (backend) and React (frontend). The system integrates with an external TMS API, uses AI for natural language understanding, and provides real-time updates via WebSockets.

**Architecture Pattern:** Layered architecture with clear separation between routes, services, and data access.

---

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         FRONTEND (React)                         │
│  ┌──────────────────┐              ┌──────────────────────┐    │
│  │  Customer Chat   │              │ Operations Dashboard │    │
│  │   Interface      │              │                      │    │
│  └────────┬─────────┘              └──────────┬───────────┘    │
│           │                                    │                 │
│           └────────────────┬───────────────────┘                │
│                            │                                     │
│                            │ HTTP / WebSocket                    │
└────────────────────────────┼─────────────────────────────────────┘
                             │
┌────────────────────────────┼─────────────────────────────────────┐
│                     BACKEND (FastAPI)                            │
│                            │                                     │
│  ┌─────────────────────────▼──────────────────────────┐         │
│  │             API LAYER (Routers)                     │         │
│  │  /conversations  /ndr  /webhooks  /eval  /ws       │         │
│  └─────────────────────┬───────────────────────────────┘         │
│                        │                                         │
│  ┌─────────────────────▼──────────────────────────┐             │
│  │           SERVICE LAYER                         │             │
│  │                                                  │             │
│  │  ┌────────────────┐  ┌──────────────────────┐  │             │
│  │  │ Conversation   │  │  TMS Client          │  │             │
│  │  │ Engine         │  │  (Rate Limited)      │  │             │
│  │  └────────┬───────┘  └──────────┬───────────┘  │             │
│  │           │                     │               │             │
│  │  ┌────────▼───────┐  ┌──────────▼──────────┐  │             │
│  │  │ AI Orchestrator│  │  NDR Processor      │  │             │
│  │  │ (LLM + Logic)  │  │  (Deduplication)    │  │             │
│  │  └────────────────┘  └─────────────────────┘  │             │
│  │                                                  │             │
│  └──────────────────────┬───────────────────────────┘             │
│                         │                                         │
│  ┌──────────────────────▼──────────────────────────┐             │
│  │            DATA ACCESS LAYER                     │             │
│  │         (SQLAlchemy ORM Models)                  │             │
│  └──────────────────────┬───────────────────────────┘             │
│                         │                                         │
│  ┌──────────────────────▼──────────────────────────┐             │
│  │           BACKGROUND JOBS                        │             │
│  │  - Polling Job (every 5 min)                    │             │
│  │  - Reminder Checker (every 5 min)               │             │
│  └──────────────────────────────────────────────────┘             │
│                                                                   │
└───────────────────────────────────────────────────────────────────┘
                             │
                 ┌───────────┴───────────┐
                 │                       │
        ┌────────▼────────┐    ┌────────▼────────┐
        │   PostgreSQL    │    │  External TMS   │
        │   Database      │    │   REST API      │
        └─────────────────┘    └─────────────────┘
                                        │
                               ┌────────▼────────┐
                               │   OpenAI API    │
                               │   (GPT-4o)      │
                               └─────────────────┘
```

---

## Component Responsibilities

### 1. Frontend (React + Vite)

#### Customer Chat Interface
**Route:** `/chat/:awb`

**Responsibilities:**
- Accept AWB input from customer
- Display conversation history
- Send customer messages via WebSocket
- Receive AI responses in real-time
- Show typing indicators
- Display conversation status (active, escalated, closed)

**Components:**
- `ChatWindow.jsx` — Message list with scroll
- `MessageInput.jsx` — Text input with send button
- `MessageBubble.jsx` — Single message (AI vs customer styling)
- `TypingIndicator.jsx` — Animated dots while AI is thinking
- `ConversationStatus.jsx` — Status badge (active, reminder sent, escalated)

---

#### Operations Dashboard
**Route:** `/dashboard`

**Responsibilities:**
- Display NDR shipment list with filters
- Show conversation metrics (rescued, pending, escalated)
- Allow search by AWB
- Display complete conversation history
- Enable human takeover
- Show shipment timeline events

**Pages:**
- `Dashboard.jsx` — Main layout with sidebar navigation
- `ShipmentList.jsx` — Table of NDRs with filters
- `ConversationView.jsx` — Full conversation history
- `MetricsOverview.jsx` — KPI cards (rescued, pending, etc.)
- `TimelineView.jsx` — Shipment event timeline

---

### 2. Backend (FastAPI)

#### API Layer (Routers)

**`app/routers/conversations.py`**
- `POST /api/conversations` — Start new conversation for AWB
- `GET /api/conversations/:id` — Get conversation details
- `GET /api/conversations/:id/messages` — Get message history
- `POST /api/conversations/:id/takeover` — Human takeover

**`app/routers/ndr.py`**
- `GET /api/ndr` — List NDR shipments (with filters, pagination)
- `GET /api/ndr/:awb` — Get single NDR details

**`app/routers/webhooks.py`**
- `POST /webhooks/ndr` — Receive TMS webhook notifications

**`app/routers/evaluation.py`**
- `POST /api/eval/conversations` — Start conversation for evaluation
- `POST /api/eval/conversations/:id/messages` — Send customer message for evaluation

**`app/routers/websocket.py`**
- `WS /ws/chat/:conversation_id` — WebSocket for real-time chat

**`app/routers/dashboard.py`**
- `GET /api/dashboard/metrics` — Get dashboard KPIs
- `GET /api/dashboard/timeline/:awb` — Get shipment timeline

---

#### Service Layer

**`app/services/conversation_engine.py`**

**Responsibilities:**
- Manage conversation state transitions
- Coordinate AI responses
- Execute business logic
- Trigger TMS write operations
- Handle escalations

**Key Methods:**
```python
async def start_conversation(awb: str, ndr: dict) -> Conversation
async def process_customer_message(conversation_id: str, message: str) -> List[Message]
async def escalate_conversation(conversation_id: str, reason: str) -> None
async def takeover_conversation(conversation_id: str, operator_id: str) -> None
```

---

**`app/services/ai_orchestrator.py`**

**Responsibilities:**
- LLM integration (OpenAI API)
- Language detection
- Intent classification
- Information extraction
- Response generation
- PII masking before LLM calls

**Key Methods:**
```python
async def detect_language(message: str) -> str  # "en", "hi", "hinglish", "ta"
async def classify_intent(message: str, reason_code: str) -> str  # "reattempt", "address_update", etc.
async def extract_information(message: str, intent: str) -> dict  # Extract date, slot, address, etc.
async def generate_response(context: dict, language: str) -> str  # Generate AI message
async def mask_pii(data: dict) -> Tuple[dict, dict]  # Mask PII, return masked data + token map
```

---

**`app/services/tms_client.py`**

**Responsibilities:**
- TMS API integration with rate limiting
- Handle retries and idempotency
- Webhook registration
- Read operations (GET NDRs, shipment details, pincode validation)
- Write operations (reattempt, address update, prepaid, RTO, opt-out)

**Key Methods:**
```python
async def get_ndr_events(page: int, per_page: int, status: str) -> dict
async def get_shipment(awb: str) -> dict
async def validate_pincode(pincode: str) -> bool
async def schedule_reattempt(awb: str, date: str, slot: str, idempotency_key: str) -> dict
async def update_address(awb: str, address: dict, idempotency_key: str) -> dict
async def convert_to_prepaid(awb: str, idempotency_key: str) -> dict
async def confirm_rto(awb: str, reason: str, idempotency_key: str) -> dict
async def register_optout(awb: str, idempotency_key: str) -> dict
```

---

**`app/services/ndr_processor.py`**

**Responsibilities:**
- NDR event deduplication
- Create conversation from NDR event
- Initial AI message generation

**Key Methods:**
```python
async def is_ndr_processed(ndr_id: str) -> bool
async def mark_ndr_processed(ndr_id: str, awb: str, source: str) -> None
async def process_ndr_event(ndr: dict) -> Conversation
```

---

**`app/services/validator.py`**

**Responsibilities:**
- Deterministic validation (no LLM)
- Date validation (today to +3 days, no Sundays, IST)
- Pincode format validation (6 digits)
- Slot validation (morning, afternoon, evening enum)

**Key Methods:**
```python
def validate_date(day_offset: int) -> Tuple[bool, Optional[str]]  # Returns (valid, error_message)
def validate_pincode_format(pincode: str) -> bool
def validate_slot(slot: str) -> bool
def parse_relative_date(text: str, language: str) -> Optional[int]  # "parso" → 2
```

---

#### Messaging Architecture

**`app/services/messaging/provider.py`** (Abstract Base Class)

**Responsibilities:**
- Abstract interface for messaging channels
- Decouple conversation logic from delivery mechanism
- Support multiple channels (WebSocket for demo, WhatsApp for production, Mock for testing)

**Key Methods:**
```python
class MessagingProvider(ABC):
    @abstractmethod
    async def send_message(self, conversation_id: str, text: str) -> bool:
        """Send message to customer via this provider"""
        pass
    
    @abstractmethod
    async def is_customer_connected(self, conversation_id: str) -> bool:
        """Check if customer is currently connected"""
        pass
    
    @abstractmethod
    async def register_conversation(self, conversation_id: str, channel_id: str) -> None:
        """Register conversation with channel (e.g., phone number, session ID)"""
        pass
    
    @abstractmethod
    async def close_conversation(self, conversation_id: str) -> None:
        """Clean up resources for this conversation"""
        pass
```

**Implementations:**

**`WebSocketProvider`** — Browser-based demo/testing
- Maintains active WebSocket connections by conversation_id
- Sends messages via `websocket.send_text()`
- Returns `is_customer_connected()` based on WebSocket state
- Used in pilot for operations dashboard testing

**`WhatsAppProvider`** (Future) — Production messaging
- Integrates with WhatsApp Business API
- Stores phone number mapping in `register_conversation()`
- Sends messages via WhatsApp API
- Returns `is_customer_connected()` as always True (async messaging)
- Used for real customer communications

**`MockMessagingProvider`** — Local testing
- Stores messages in memory list
- Always returns `is_customer_connected() = True`
- Used in unit tests and local development

**Provider Selection:**
```python
# app/main.py
def get_messaging_provider() -> MessagingProvider:
    provider_type = os.getenv("MESSAGING_PROVIDER", "websocket")
    
    if provider_type == "websocket":
        return WebSocketProvider()
    elif provider_type == "whatsapp":
        return WhatsAppProvider(api_key=os.getenv("WHATSAPP_API_KEY"))
    elif provider_type == "mock":
        return MockMessagingProvider()
    else:
        raise ValueError(f"Unknown provider: {provider_type}")
```

**Rationale:**
- Separation of concerns: ConversationEngine doesn't know about WebSockets/WhatsApp
- Testability: Use MockProvider in tests without spinning up WebSocket server
- Future-proof: Add SMS, Telegram, or other channels without changing conversation logic

---

#### Background Jobs

**`app/jobs/polling.py`**

**Runs:** Every 5 minutes via APScheduler

**Responsibilities:**
- Poll TMS for new NDR events
- Early termination when all NDRs on page are already processed
- Respect rate limit (max 25 pages per cycle)

---

**`app/jobs/reminders.py`**

**Runs:** Every 5 minutes via APScheduler

**Responsibilities:**
- Find conversations waiting > 60 minutes without reminder
- Send in-app reminder message
- Find conversations with reminder > 60 minutes without response
- Escalate to operations team

---

#### Middleware

**`app/middleware/rate_limiter.py`**

**Responsibilities:**
- Global rate limiter for TMS API (30 req/min)
- Async lock-based slot reservation
- Automatic waiting when at capacity

---

### 3. Database (PostgreSQL)

**See `docs/database-schema.md` for full schema**

**Key Tables (9 total):**
- `customers` — Single source of truth for customer identity, encrypted phone, opt-out status
- `shipments` — NDR shipment data from TMS, links to customers via FK
- `conversations` — Conversation state and metadata, encrypted PII token map
- `messages` — All messages (AI, customer, ops)
- `conversation_outcomes` — Final resolution data
- `timeline_events` — Audit trail for all actions
- `processed_ndrs` — Deduplication tracking
- `idempotency_records` — TMS write deduplication
- `brand_configs` — Brand-specific policies (optional, future)

---

## Data Flow Diagrams

### Flow 1: NDR Event → Conversation Start

```
┌─────────┐
│   TMS   │ Delivery fails
└────┬────┘
     │
     │ 1. POST webhook /webhooks/ndr
     ▼
┌─────────────────────┐
│ Webhook Handler     │ Check if processed
└────┬────────────────┘
     │
     │ 2. If new NDR
     ▼
┌─────────────────────┐
│ NDR Processor       │ Create conversation
└────┬────────────────┘
     │
     │ 3. Generate initial message
     ▼
┌─────────────────────┐
│ AI Orchestrator     │ Detect language, generate greeting
└────┬────────────────┘
     │
     │ 4. Save message
     ▼
┌─────────────────────┐
│ Database            │ Store conversation + message
└─────────────────────┘
```

---

### Flow 2: Customer Message → AI Response

```
┌─────────────┐
│  Customer   │ Sends message via WebSocket
└──────┬──────┘
       │
       │ 1. WS message
       ▼
┌──────────────────────┐
│ WebSocket Handler    │ Receive message
└──────┬───────────────┘
       │
       │ 2. Process message
       ▼
┌──────────────────────┐
│ Conversation Engine  │ Check state, validate
└──────┬───────────────┘
       │
       │ 3. Classify intent
       ▼
┌──────────────────────┐
│ AI Orchestrator      │ LLM: intent + extraction
└──────┬───────────────┘
       │
       │ 4. Validate extracted data
       ▼
┌──────────────────────┐
│ Validator Service    │ Check date, pincode, slot
└──────┬───────────────┘
       │
       │ 5. If valid, confirm with customer
       ▼
┌──────────────────────┐
│ AI Orchestrator      │ Generate confirmation message
└──────┬───────────────┘
       │
       │ 6. Save messages
       ▼
┌──────────────────────┐
│ Database             │ Store customer + AI messages
└──────┬───────────────┘
       │
       │ 7. Send AI response
       ▼
┌──────────────────────┐
│ WebSocket → Customer │ Real-time delivery
└──────────────────────┘
```

---

### Flow 3: Confirmation → TMS Write

```
┌─────────────┐
│  Customer   │ "Haan sahi hai"
└──────┬──────┘
       │
       │ 1. Confirmation detected
       ▼
┌──────────────────────┐
│ Conversation Engine  │ Transition to TMS_WRITE state
└──────┬───────────────┘
       │
       │ 2. Generate idempotency key
       ▼
┌──────────────────────┐
│ TMS Client           │ Wait for rate limit slot
└──────┬───────────────┘
       │
       │ 3. POST with Idempotency-Key header
       ▼
┌──────────────────────┐
│ TMS API              │ Execute reattempt/address/etc.
└──────┬───────────────┘
       │
       │ 4. Response (200 OK or error)
       ▼
┌──────────────────────┐
│ Conversation Engine  │ Record outcome
└──────┬───────────────┘
       │
       │ 5. Update conversation state to CLOSED
       ▼
┌──────────────────────┐
│ Database             │ Save outcome, timeline event
└──────┬───────────────┘
       │
       │ 6. Send success message
       ▼
┌──────────────────────┐
│ Customer             │ "Done! Courier will arrive..."
└──────────────────────┘
```

---

## Security Architecture

### 1. PII Encryption & Protection

**Encryption at Rest:**

All PII stored in database is encrypted using **Fernet symmetric encryption** (AES 128-bit in CBC mode):

```python
# app/security/encryption.py
from cryptography.fernet import Fernet
import os

class PIIEncryption:
    def __init__(self):
        # Load key from environment variable
        key = os.getenv("PII_ENCRYPTION_KEY")
        if not key:
            raise ValueError("PII_ENCRYPTION_KEY not set")
        self.cipher = Fernet(key.encode())
    
    def encrypt(self, plaintext: str) -> str:
        """Encrypt plaintext and return base64 string"""
        return self.cipher.encrypt(plaintext.encode()).decode()
    
    def decrypt(self, ciphertext: str) -> str:
        """Decrypt ciphertext and return plaintext"""
        return self.cipher.decrypt(ciphertext.encode()).decode()

pii_encryption = PIIEncryption()
```

**Encrypted Fields:**
- `customers.phone_encrypted` — Customer phone number
- `conversations.pii_token_map_encrypted` — PII tokens extracted from messages

**Hashed Fields (for lookups, irreversible):**
- `customers.phone_hash` — SHA256 hash for phone lookup
- `customers.id` — SHA256 hash used as primary key

**Key Management:**
- Encryption key stored in environment variable `PII_ENCRYPTION_KEY`
- Generated once during deployment using `Fernet.generate_key()`
- Rotation strategy: TBD post-pilot (requires re-encrypting all records)

---

### 2. PII Masking for LLM Calls

**Before sending to OpenAI:**
```python
# app/security/pii_masker.py
class PIIMasker:
    def mask(self, data: dict) -> Tuple[dict, dict]:
        """Replace PII with tokens, return masked data + token map"""
        token_map = {}
        masked_data = data.copy()
        
        # Example: Mask phone numbers
        if "customer_phone" in masked_data:
            token = f"PHONE_TOKEN_{uuid.uuid4().hex[:8]}"
            token_map[token] = masked_data["customer_phone"]
            masked_data["customer_phone"] = token
        
        # Mask addresses
        if "address" in masked_data:
            token = f"ADDRESS_TOKEN_{uuid.uuid4().hex[:8]}"
            token_map[token] = masked_data["address"]
            masked_data["address"] = token
        
        return masked_data, token_map
    
    def unmask(self, text: str, token_map: dict) -> str:
        """Replace tokens with actual PII"""
        result = text
        for token, value in token_map.items():
            result = result.replace(token, value)
        return result
```

**Usage:**
```python
# Mask before LLM call
masked_data, token_map = pii_masker.mask(customer_data)
llm_response = await openai.chat.completions.create(messages=[masked_data])

# Store encrypted token map in database
encrypted_map = pii_encryption.encrypt(json.dumps(token_map))
conversation.pii_token_map_encrypted = encrypted_map

# Unmask LLM response before TMS write
decrypted_map = json.loads(pii_encryption.decrypt(conversation.pii_token_map_encrypted))
actual_address = pii_masker.unmask(llm_response, decrypted_map)
```

---

### 3. PII-Safe Logging

**Custom Log Formatter:**
```python
# app/security/logging.py
class PIISafeFormatter(logging.Formatter):
    PII_PATTERNS = [
        (r'\b\d{10}\b', '<PHONE_REDACTED>'),  # 10-digit phone numbers
        (r'\b\d{6}\b', '<PINCODE_REDACTED>'),  # 6-digit pincodes
        # Add more patterns as needed
    ]
    
    def format(self, record):
        message = super().format(record)
        for pattern, replacement in self.PII_PATTERNS:
            message = re.sub(pattern, replacement, message)
        return message
```

**Logging Rules:**
- Never log plaintext phone numbers, addresses, or customer names
- Use token IDs instead (e.g., "Processing conversation for PHONE_TOKEN_abc123")
- Sanitize error messages before logging
- Use PIISafeFormatter for all handlers

---

### 4. Data Retention Policy

**Retention Periods:**
- **Conversations, Messages, Outcomes:** 90 days (legal requirement for delivery disputes)
- **Customer PII:** 90 days after last conversation
- **Timeline Events:** 90 days (audit trail)
- **Idempotency Records:** 7 days (after TMS operations complete)
- **Processed NDRs:** 30 days (after reconciliation)

**Automated Cleanup Job:**
```python
# app/jobs/cleanup.py
async def cleanup_old_data():
    cutoff_date = datetime.utcnow() - timedelta(days=90)
    
    # Delete old messages
    await db.execute(
        delete(Message).where(Message.created_at < cutoff_date)
    )
    
    # Delete old conversations (cascades to messages, outcomes)
    await db.execute(
        delete(Conversation).where(Conversation.created_at < cutoff_date)
    )
    
    # Delete old customers with no recent conversations
    await db.execute(
        delete(Customer).where(
            and_(
                Customer.updated_at < cutoff_date,
                ~exists(select(1).where(Shipment.customer_id == Customer.id))
            )
        )
    )
```

**Runs:** Daily at 2 AM IST via APScheduler

---

### 5. Authentication

**Operations Dashboard:**
- Simple API key authentication (pilot)
- API key in `Authorization: Bearer <key>` header
- Stored in environment variable `OPS_API_KEY`

**Customer Chat:**
- No authentication (open access via AWB)
- AWB serves as conversation identifier

**Future:** JWT-based auth with user accounts for operations team

---

### 6. Rate Limiting

**TMS API:**
- Global rate limiter: 30 req/min
- Request queue with async lock
- Automatic waiting when at capacity

**Customer API:**
- Per-IP rate limiting (FastAPI Slowapi middleware)
- 100 requests per minute per IP

---

### 7. Input Validation

**All API endpoints:**
- Pydantic schemas for request validation
- Sanitize HTML/JavaScript in customer messages
- Validate AWB format before database queries
- SQL injection protection via SQLAlchemy ORM

---

## Scalability Considerations

### Current Design (Pilot)

**Supports:**
- 2,000 NDRs/day
- ~1,400 active conversations/day
- 100 concurrent WebSocket connections
- 40 concurrent operations users

**Bottlenecks:**
- TMS API rate limit (30 req/min) — shared across all operations
- Single Python process (can scale horizontally if needed)

---

### Future Scaling (Post-Pilot)

**If > 10,000 NDRs/day:**

1. **Horizontal Scaling:**
   - Deploy multiple FastAPI instances behind load balancer
   - Shared PostgreSQL database
   - Distributed rate limiter via Redis

2. **Background Job Scaling:**
   - Move from APScheduler to Celery with Redis broker
   - Distribute polling job across workers

3. **WebSocket Scaling:**
   - Use Redis Pub/Sub for WebSocket message broadcasting
   - Sticky sessions on load balancer

4. **Database Optimization:**
   - Read replicas for dashboard queries
   - Partitioning for messages table (by date)

---

## Deployment Architecture (Future)

```
┌──────────────────────────────────────────────────────┐
│                   Load Balancer (nginx)              │
└───────┬────────────────────────────────┬─────────────┘
        │                                │
   ┌────▼────────┐                 ┌────▼────────┐
   │  FastAPI    │                 │  FastAPI    │
   │  Instance 1 │                 │  Instance 2 │
   └────┬────────┘                 └────┬────────┘
        │                                │
        └────────────┬───────────────────┘
                     │
            ┌────────▼────────┐
            │   PostgreSQL    │
            │   (Primary +    │
            │   Read Replica) │
            └─────────────────┘
```

---

## Technology Choices Rationale

### Why FastAPI?
- **Async-native:** Perfect for I/O-bound TMS API calls and WebSocket connections
- **Auto docs:** OpenAPI spec auto-generated (critical for evaluation endpoint verification)
- **Pydantic:** Type-safe request/response validation
- **Performance:** Comparable to Node.js Express

### Why SQLAlchemy?
- **Mature:** Battle-tested Python ORM
- **Alembic integration:** Database migrations
- **Type hints:** Modern Python type support

### Why PostgreSQL?
- **JSONB support:** Store conversation outcomes, timeline events
- **Full-text search:** Future feature for conversation search
- **Transactions:** ACID guarantees for idempotency

### Why WebSockets?
- **Real-time:** Customer sees AI responses instantly
- **Bidirectional:** Ops dashboard receives live updates
- **Built-in:** FastAPI has native WebSocket support

---

## Module Dependencies

```
Routers (API Layer)
  ↓
Services (Business Logic)
  ↓ ↓ ↓
  │ │ └─→ Validators (Deterministic checks)
  │ └───→ AI Orchestrator (LLM integration)
  └─────→ TMS Client (External API)
           ↓
       Rate Limiter (Middleware)
```

**Dependency Rules:**
- Routers only call Services (never direct database access)
- Services orchestrate business logic
- Services can call other Services
- No circular dependencies
- Database models are shared across all layers

---

## Configuration Management

**Environment Variables (.env):**
```
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/dellivery

# TMS API
TMS_API_BASE_URL=https://d2fx6o52qv8n2b.cloudfront.net
TMS_API_KEY=<your_key>

# OpenAI
OPENAI_API_KEY=<your_key>
OPENAI_MODEL=gpt-4o

# Operations Dashboard
OPS_API_KEY=<random_secure_key>

# App Config
ENV=development  # or production
DEBUG=true
LOG_LEVEL=INFO
```

**Loading config:**
```python
# app/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    tms_api_base_url: str
    tms_api_key: str
    openai_api_key: str
    openai_model: str = "gpt-4o"
    ops_api_key: str
    env: str = "development"
    debug: bool = False
    log_level: str = "INFO"
    
    class Config:
        env_file = ".env"

settings = Settings()
```

---

## Next Steps

After architecture approval:
1. Implement database schema (`docs/database-schema.md`)
2. Define API contracts (`docs/api-contracts.md`)
3. Begin Milestone 3: Backend implementation
