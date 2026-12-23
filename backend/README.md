# Dellivery NDR Rescue - Backend

Python FastAPI backend for the Dellivery NDR Rescue platform.

## Setup

### Prerequisites

- Python 3.11+
- PostgreSQL 14+
- OpenAI API key
- TMS API key

### Installation

1. **Create virtual environment:**

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

2. **Install dependencies:**

```bash
pip install -r requirements.txt
```

3. **Configure environment:**

```bash
cp .env.example .env
# Edit .env with your credentials
```

4. **Generate encryption key:**

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
# Copy output to ENCRYPTION_KEY in .env
```

5. **Initialize database:**

```bash
# Create database
createdb dellivery_ndr

# Run migrations (once Alembic is configured)
alembic upgrade head
```

### Development

**Run server:**

```bash
uvicorn app.main:app --reload
```

**Access API docs:**
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

**Run tests:**

```bash
pytest
```

## Project Structure

```
backend/
├── app/
│   ├── main.py                 # FastAPI application entry point
│   ├── config.py               # Configuration management
│   ├── database.py             # SQLAlchemy async setup
│   ├── models/                 # Database models
│   │   ├── customer.py
│   │   ├── shipment.py
│   │   ├── ndr_event.py
│   │   ├── conversation.py
│   │   ├── message.py
│   │   ├── conversation_outcome.py
│   │   ├── timeline_event.py
│   │   ├── processed_ndr.py
│   │   └── idempotency_record.py
│   ├── schemas/                # Pydantic request/response schemas
│   ├── routers/                # API endpoints
│   │   ├── conversations.py
│   │   ├── ndr.py
│   │   ├── webhooks.py
│   │   └── dashboard.py
│   ├── services/               # Business logic
│   │   ├── tms_client.py
│   │   ├── conversation_engine.py
│   │   └── ndr_processor.py
│   ├── integrations/           # External APIs
│   │   └── llm_provider.py
│   ├── middleware/             # Middleware
│   │   └── rate_limiter.py
│   ├── utils/                  # Utilities
│   │   ├── pii_encryption.py
│   │   ├── pii_masking.py
│   │   └── phone_lookup.py
│   └── jobs/                   # Background jobs
│       ├── scheduler.py
│       ├── polling.py
│       └── reminders.py
├── alembic/                    # Database migrations
├── tests/                      # Test suite
├── requirements.txt            # Python dependencies
├── .env.example                # Environment template
└── README.md                   # This file
```

## Implementation Status

- [x] **Milestone 3:** Backend foundation ✅ COMPLETE
  - [x] Project structure
  - [x] Database models with PII encryption
  - [x] Configuration management
  - [x] PII encryption/masking utilities
  - [x] TMS client with rate limiting
  - [x] NDR processor service
  - [x] Background jobs implementation
  - [x] Alembic migrations setup
  - [x] Unit tests (5 test files)
  
- [ ] **Milestone 4:** Conversation Engine & AI Orchestration
- [ ] **Milestone 5:** TMS Write-back & Timeline
- [ ] **Milestone 6:** Customer Chat Interface
- [ ] **Milestone 7:** Operations Dashboard
- [ ] **Milestone 8:** Evaluation & Deployment

## Development Guidelines

### Database Queries

Always use async sessions:

```python
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from fastapi import Depends

@router.get("/example")
async def example(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Customer).where(Customer.id == id))
    customer = result.scalar_one_or_none()
```

### PII Handling

Encrypt PII before storing:

```python
from app.utils import pii_encryption

# Encrypt
phone_encrypted = pii_encryption.encrypt("9876543210")

# Decrypt
phone = pii_encryption.decrypt(phone_encrypted)
```

Mask PII before LLM calls:

```python
from app.utils import pii_masker

# Mask
masked_text, token_map = pii_masker.mask_message("My phone is 9876543210")
# masked_text: "My phone is <PHONE_TOKEN_1>"

# Unmask
original_text = pii_masker.unmask_message(masked_text, token_map)
```

### Logging

Never log PII in plaintext:

```python
import logging

logger = logging.getLogger(__name__)

# NEVER DO THIS:
logger.info(f"Customer phone: {phone}")  # ❌

# DO THIS:
logger.info(f"Customer ID: {customer_id}")  # ✅
```

## API Endpoints

See `docs/api-contracts.md` for complete API specification.

**Core Endpoints:**
- `POST /api/conversations` - Start conversation
- `GET /api/conversations/:id` - Get conversation
- `POST /webhooks/ndr` - TMS webhook
- `GET /api/dashboard/metrics` - Dashboard KPIs
- `WS /ws/chat/:id` - Real-time chat

## Testing

Run test suite:

```bash
# All tests
pytest

# With coverage
pytest --cov=app --cov-report=html

# Specific test file
pytest tests/test_pii_encryption.py
```

## Security

- **PII Encryption:** Fernet (AES-128-CBC with HMAC)
- **Phone Lookup:** HMAC-SHA256 with secret key
- **API Authentication:** Bearer token for ops dashboard
- **Rate Limiting:** 30 req/min for TMS API
- **Retention:** 90-day automatic cleanup

## Production Deployment

Before deploying to production:

1. Set `ENVIRONMENT=production` in `.env`
2. Set `ENABLE_EVAL_ENDPOINTS=false`
3. Use strong `SECRET_KEY` and `ENCRYPTION_KEY`
4. Use strong `OPS_API_KEY`
5. Enable TMS webhook HMAC verification (if available)
6. Configure PostgreSQL connection pooling
7. Set up monitoring and logging

## License

TBD
